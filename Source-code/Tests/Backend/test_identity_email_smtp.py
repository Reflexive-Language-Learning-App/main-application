"""Real-SMTP-configured branch of `identity/email.py` (Stage 4 + 5 open
item #8) — the gap flagged after the two delivery commits: neither
`test_identity_stage4.py` nor `test_identity_stage5.py` ever sets
`smtp_host`/`smtp_user`, so both only ever exercise the console-log
fallback. These tests set it and prove the other branch — an actual
send over STARTTLS + AUTH — really reaches an SMTP server, plus that a
*failed* send still falls back to the exact log line the two stage
suites already assert on via `caplog`.

Unit-level against `identity/email.py` directly, not through the ASGI
app or Postgres: what's under test is "does this module's SMTP branch
actually speak SMTP", which has nothing to do with the request/response
cycle `test_identity_stage4.py`/`test_identity_stage5.py` cover — those
two are left exactly as they were.
"""

import email as stdlib_email
import logging
import ssl
import subprocess

import pytest
from aiosmtpd.controller import Controller
from aiosmtpd.smtp import AuthResult

from app.core.config import Settings
from app.modules.identity import email as email_mod


def _accept_any_auth(*args, **kwargs) -> AuthResult:
    """This fake server exists only to prove the real STARTTLS + AUTH +
    DATA flow our code drives actually completes — it is not verifying
    anyone's credentials, so it accepts whatever `identity/email.py`
    sends."""
    return AuthResult(success=True)


class _CapturingHandler:
    def __init__(self) -> None:
        self.messages: list[tuple[str, list[str], str]] = []

    async def handle_DATA(self, server, session, envelope):
        self.messages.append(
            (
                envelope.mail_from,
                envelope.rcpt_tos,
                envelope.content.decode("utf8", errors="replace"),
            )
        )
        return "250 Message accepted for delivery"


@pytest.fixture
def fake_smtp_server(tmp_path, monkeypatch):
    """Starts a local STARTTLS-capable SMTP server on 127.0.0.1:1025
    behind a throwaway self-signed cert, points `identity/email.py`'s
    module-level `settings` at it for the duration of the test, and
    yields the handler so a test can inspect what actually arrived.

    `validate_certs=False` is patched into every `aiosmtplib.send` call
    here because the cert is self-signed and exists only so STARTTLS has
    something to negotiate — this says nothing about whether a real
    provider's certificate (Gmail's included) would validate; it would,
    and production doesn't set this flag.
    """
    key = tmp_path / "key.pem"
    crt = tmp_path / "cert.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", str(key), "-out", str(crt),
            "-days", "1", "-nodes", "-subj", "/CN=localhost",
        ],
        check=True,
        capture_output=True,
    )

    handler = _CapturingHandler()
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ctx.load_cert_chain(str(crt), str(key))
    controller = Controller(
        handler,
        hostname="127.0.0.1",
        port=1025,
        require_starttls=False,
        tls_context=ctx,
        auth_require_tls=False,
        authenticator=_accept_any_auth,
    )
    controller.start()

    monkeypatch.setattr(
        email_mod,
        "settings",
        Settings(
            smtp_host="127.0.0.1",
            smtp_port=1025,
            smtp_user="test@example.com",
            smtp_pass="irrelevant-fake-server-accepts-anything",
            email_from="no-reply@example.com",
            frontend_url="https://app.example.com",
        ),
    )

    orig_send = email_mod.aiosmtplib.send

    async def _send_without_cert_validation(*args, **kwargs):
        kwargs["validate_certs"] = False
        return await orig_send(*args, **kwargs)

    monkeypatch.setattr(email_mod.aiosmtplib, "send", _send_without_cert_validation)

    try:
        yield handler
    finally:
        controller.stop()


@pytest.fixture
def unreachable_smtp(monkeypatch):
    """Points `identity/email.py` at a port nothing listens on, so a
    real connection attempt really fails — unlike
    `test_identity_stage4.py`/`test_identity_stage5.py`, which never
    configure SMTP at all (`_smtp_configured()` is false there, so the
    try/except around the actual send never even runs)."""
    monkeypatch.setattr(
        email_mod,
        "settings",
        Settings(
            smtp_host="127.0.0.1",
            smtp_port=1,  # nothing listens here
            smtp_user="test@example.com",
            smtp_pass="irrelevant",
            email_from="no-reply@example.com",
        ),
    )


def _decoded_bodies(raw_mime: str) -> tuple[str | None, dict[str, str]]:
    """Parse a captured MIME message into `(subject, {content_type: decoded_body})`."""
    msg = stdlib_email.message_from_string(raw_mime)
    bodies: dict[str, str] = {}
    for part in msg.walk():
        if part.is_multipart():
            continue
        payload = part.get_payload(decode=True)
        if payload is not None:
            charset = part.get_content_charset() or "utf-8"
            bodies[part.get_content_type()] = payload.decode(charset)
    return msg["Subject"], bodies


async def test_verification_email_sent_via_smtp_when_configured(fake_smtp_server) -> None:
    await email_mod.deliver_verification_email(
        "someone@example.com", "fake-jwt-token-123"
    )

    assert fake_smtp_server.messages, "fake SMTP server received nothing"
    mail_from, rcpt_tos, content = fake_smtp_server.messages[0]
    subject, bodies = _decoded_bodies(content)
    assert mail_from == "no-reply@example.com"
    assert rcpt_tos == ["someone@example.com"]
    assert subject == "Verify your email"
    assert "https://app.example.com/auth/verify-email?token=fake-jwt-token-123" in bodies["text/plain"]
    assert "https://app.example.com/auth/verify-email?token=fake-jwt-token-123" in bodies["text/html"]
    assert "Click here to verify your email" in bodies["text/html"]


async def test_password_reset_email_sent_via_smtp_when_configured(fake_smtp_server) -> None:
    await email_mod.deliver_password_reset_email(
        "someone@example.com", "fake-reset-token-456"
    )

    assert fake_smtp_server.messages, "fake SMTP server received nothing"
    mail_from, rcpt_tos, content = fake_smtp_server.messages[0]
    subject, bodies = _decoded_bodies(content)
    assert mail_from == "no-reply@example.com"
    assert rcpt_tos == ["someone@example.com"]
    assert subject == "Reset your password"
    assert "https://app.example.com/auth/reset-password?token=fake-reset-token-456" in bodies["text/plain"]
    assert "https://app.example.com/auth/reset-password?token=fake-reset-token-456" in bodies["text/html"]
    assert "Click here to reset your password" in bodies["text/html"]


async def test_verification_email_falls_back_to_log_on_smtp_failure(
    unreachable_smtp, caplog
) -> None:
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        await email_mod.deliver_verification_email(
            "someone@example.com", "fake-jwt-token-789"
        )

    assert any(
        "verification email (console-log stand-in" in record.getMessage()
        and "fake-jwt-token-789" in record.getMessage()
        for record in caplog.records
    ), "a failed SMTP send did not fall back to the console-log stand-in"


async def test_password_reset_email_falls_back_to_log_on_smtp_failure(
    unreachable_smtp, caplog
) -> None:
    with caplog.at_level(logging.INFO, logger="app.identity.email"):
        await email_mod.deliver_password_reset_email(
            "someone@example.com", "fake-reset-token-999"
        )

    assert any(
        "password reset email (console-log stand-in" in record.getMessage()
        and "fake-reset-token-999" in record.getMessage()
        for record in caplog.records
    ), "a failed SMTP send did not fall back to the console-log stand-in"
