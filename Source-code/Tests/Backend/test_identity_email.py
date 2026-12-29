"""Rules in `identity/email.py`: links, rendering, headers and fallback.

No SMTP server or database: `aiosmtplib.send` is replaced with a recorder.
`test_identity_email_smtp.py` covers the real network round trip.
"""

import logging

import pytest

from app.core.config import Settings
from app.modules.identity import email as email_mod

LOGGER = "app.identity.email"
TOKEN = "secret-token-123"
RECIPIENT = "learner@example.com"
DELIVERIES = [
    (email_mod.deliver_verification_email, "/auth/verify-email", "verification"),
    (email_mod.deliver_password_reset_email, "/auth/reset-password", "password reset"),
]


def _configure(monkeypatch, **overrides) -> None:
    values = dict(
        environment="production",
        frontend_url="https://app.example.com",
        smtp_host="smtp.example.com",
        smtp_port=2525,
        smtp_user="mailer@example.com",
        smtp_pass="password",
        email_from="Reflexive <no-reply@example.com>",
    )
    values.update(overrides)
    monkeypatch.setattr(email_mod, "settings", Settings(**values))


@pytest.fixture
def sent(monkeypatch):
    calls = []

    async def _record(message, **kwargs):
        calls.append((message, kwargs))

    _configure(monkeypatch)
    monkeypatch.setattr(email_mod.aiosmtplib, "send", _record)
    return calls


@pytest.fixture
def failing_send(monkeypatch):
    async def _fail(message, **kwargs):
        raise ConnectionError(f"refused for {message['To']}: {message.as_string()}")

    monkeypatch.setattr(email_mod.aiosmtplib, "send", _fail)


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (1, "1 second"),
        (90, "90 seconds"),
        (60, "1 minute"),
        (5400, "90 minutes"),
        (3600, "1 hour"),
        (86400, "24 hours"),
    ],
)
def test_expiry_uses_largest_exact_unit(seconds, expected) -> None:
    assert email_mod._expiry(seconds) == expected


def test_expiry_rejects_fractional_seconds() -> None:
    with pytest.raises(ValueError):
        email_mod._expiry(1.5)


def test_auth_url_trims_slash_and_encodes_token(monkeypatch) -> None:
    _configure(monkeypatch, frontend_url="https://app.example.com/")
    assert (
        email_mod._build_auth_url("/auth/verify-email", "a b&c=d")
        == "https://app.example.com/auth/verify-email?token=a+b%26c%3Dd"
    )


@pytest.mark.parametrize("mail", [email_mod._VERIFY, email_mod._RESET])
def test_rendered_email_has_copy_expiry_and_escaped_link(mail) -> None:
    url = 'https://app.example.com/x?a=1&b="<script>'
    text, body = email_mod._render_link_email(mail, url)
    expiry = f"This link expires in {email_mod._expiry(mail.lifetime)}."

    assert url in text
    assert "<script>" not in body
    assert body.count('href="https://app.example.com/x?a=1&amp;b=&quot;&lt;script&gt;"') == 2
    for copy in (mail.heading, mail.intro, mail.action, mail.notice, expiry):
        assert copy in text
        assert copy in body


@pytest.mark.parametrize(("deliver", "path", "kind"), DELIVERIES)
async def test_message_and_transport(sent, deliver, path, kind) -> None:
    await deliver(RECIPIENT, TOKEN)

    (message, options), = sent
    assert message["To"] == RECIPIENT
    assert message["From"] == "Reflexive <no-reply@example.com>"
    assert message["Date"].datetime.utcoffset().total_seconds() == 0
    assert message["Message-ID"].endswith("@example.com>")
    assert message.get_content_type() == "multipart/alternative"
    assert [part.get_content_type() for part in message.iter_parts()] == ["text/plain", "text/html"]
    assert f"https://app.example.com{path}?token={TOKEN}" in message.get_body(("plain",)).get_content()
    assert options == dict(
        hostname="smtp.example.com",
        port=2525,
        username="mailer@example.com",
        password="password",
        start_tls=True,
        timeout=15,
    )


async def test_sender_falls_back_to_smtp_user(sent, monkeypatch) -> None:
    _configure(monkeypatch, email_from="")
    await email_mod.deliver_verification_email(RECIPIENT, TOKEN)
    assert sent[0][0]["From"] == "mailer@example.com"


async def test_successful_send_never_logs_token(sent, monkeypatch, caplog) -> None:
    _configure(monkeypatch, environment="development", frontend_url="http://localhost:5173")
    with caplog.at_level(logging.INFO, logger=LOGGER):
        await email_mod.deliver_password_reset_email(RECIPIENT, TOKEN)
    assert "SMTP delivered" in caplog.text
    assert TOKEN not in caplog.text


@pytest.mark.parametrize(("deliver", "path", "kind"), DELIVERIES)
@pytest.mark.parametrize(
    ("environment", "frontend_url"),
    [
        ("production", "https://app.example.com"),
        ("production", "http://localhost:5173"),
        ("development", "https://app.example.com"),
    ],
)
async def test_failed_send_outside_local_leaks_nothing(
    monkeypatch, failing_send, caplog, deliver, path, kind, environment, frontend_url
) -> None:
    _configure(monkeypatch, environment=environment, frontend_url=frontend_url)
    with caplog.at_level(logging.INFO, logger=LOGGER):
        await deliver(RECIPIENT, TOKEN)  # must not raise

    assert "SMTP delivery failed" in caplog.text
    assert "ConnectionError" in caplog.text
    assert TOKEN not in caplog.text
    assert RECIPIENT not in caplog.text


@pytest.mark.parametrize(("deliver", "path", "kind"), DELIVERIES)
@pytest.mark.parametrize(
    ("environment", "frontend_url"),
    [
        ("Development", "http://localhost:5173"),
        ("test", "http://127.0.0.1:5173"),
        ("testing", "http://[::1]:5173"),
    ],
)
async def test_unconfigured_local_logs_token(
    monkeypatch, caplog, deliver, path, kind, environment, frontend_url
) -> None:
    _configure(monkeypatch, smtp_host="", environment=environment, frontend_url=frontend_url)
    with caplog.at_level(logging.INFO, logger=LOGGER):
        await deliver(RECIPIENT, TOKEN)
    assert f"{kind} email (console-log stand-in, open item #8): to={RECIPIENT} token={TOKEN}" in caplog.text


@pytest.mark.parametrize("missing", ["smtp_host", "smtp_user"])
async def test_unconfigured_production_warns_without_token(monkeypatch, caplog, missing) -> None:
    _configure(monkeypatch, **{missing: ""})
    with caplog.at_level(logging.INFO, logger=LOGGER):
        await email_mod.deliver_verification_email(RECIPIENT, TOKEN)
    assert "SMTP unconfigured" in caplog.text
    assert TOKEN not in caplog.text
    assert RECIPIENT not in caplog.text
