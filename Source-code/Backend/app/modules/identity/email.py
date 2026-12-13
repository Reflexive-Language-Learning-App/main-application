"""Real SMTP delivery for the Stage 4 verification email and the Stage 5
password-reset email — the same provider decision, applied to both, per
`manager.py`'s own `on_after_forgot_password` docstring ("same logger and
format as `on_after_request_verify`, so swapping in a real provider is
one change for both emails").

Open item #8 (`Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` §9): "a real provider (SMTP, Resend
or similar) is still open and must be decided before this ships to
anyone outside the dev console." Decision made here: generic SMTP over
STARTTLS (`smtp_host`/`smtp_port`, not a provider-specific `service:
"gmail"` shortcut) — Gmail's App-Password flow speaks this, and so does
any other STARTTLS provider, so swapping providers later is a settings
change, not a code change.

Async, not the stdlib `smtplib` directly: both `UserManager.
on_after_request_verify` and `on_after_forgot_password` (`manager.py`)
are awaited in-line, inside the request's own event loop, before the
triggering route returns a response — a blocking `smtplib` call there
would stall that worker for every call until the SMTP round trip
finishes. `aiosmtplib` does the same AUTH LOGIN/STARTTLS handshake
without blocking the loop.

Falls back to the exact console-log stand-in each stage shipped with
whenever `smtp_host`/`smtp_user` aren't set, and again if a configured
send actually fails. This is deliberate, not a leftover: it is what
keeps local dev and `test_identity_stage4.py` / `test_identity_stage5.py`
(both caplog-based, no SMTP server available, both assert on these exact
log formats) passing unchanged — Axiom 5/6, nothing here may touch
either already-passing suite — and it means an SMTP outage degrades a
send instead of 500-ing the request that triggered it (the token is
still recoverable from the log, and both `.../send` and `.../request`
can be retried).
"""

import html
import logging
from email.message import EmailMessage
from urllib.parse import urlencode

import aiosmtplib

from app.core.config import get_settings

logger = logging.getLogger("app.identity.email")

settings = get_settings()


def _smtp_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_user)


def _build_auth_url(path: str, token: str) -> str:
    """Build a frontend auth URL with a URL-encoded `?token=` query param."""
    base = settings.frontend_url.rstrip("/")
    return f"{base}{path}?{urlencode({'token': token})}"


def _render_link_email(intro: str, link_text: str, url: str, outro: str) -> tuple[str, str]:
    """Return `(text_body, html_body)` with a clickable anchor in HTML."""
    escaped_url = html.escape(url, quote=True)
    escaped_intro = html.escape(intro)
    escaped_link_text = html.escape(link_text)
    escaped_outro = html.escape(outro)

    text_body = f"{intro}\n\n{link_text}: {url}\n\n{outro}"
    html_body = (
        "<!doctype html>"
        "<html><body style=\"font-family: system-ui, -apple-system, sans-serif; line-height: 1.5; color: #11141a;\">"
        f"<p>{escaped_intro}</p>"
        f"<p><a href=\"{escaped_url}\" style=\"display: inline-block; padding: 10px 16px; "
        "background-color: #5b4bff; color: #ffffff; text-decoration: none; "
        f"border-radius: 6px; font-weight: 600;\">{escaped_link_text}</a></p>"
        f"<p style=\"color: #656c60; font-size: 13px;\">{escaped_outro}</p>"
        "</body></html>"
    )
    return text_body, html_body


async def _send(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    """Raises on failure — each `deliver_*` function below decides its
    own fallback rather than this shared helper swallowing errors for
    both callers identically."""
    message = EmailMessage()
    message["From"] = settings.email_from or settings.smtp_user
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    await aiosmtplib.send(
        message,
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_user,
        password=settings.smtp_pass,
        start_tls=True,
    )


def _log_verification_stand_in(to_email: str, token: str) -> None:
    """The original Stage 4 delivery point, unchanged in format —
    `test_identity_stage4.py::_extract_token` parses this exact string
    out of `caplog`."""
    logger.info(
        "verification email (console-log stand-in, open item #8): "
        "to=%s token=%s",
        to_email,
        token,
    )


def _log_reset_stand_in(to_email: str, token: str) -> None:
    """The original Stage 5 delivery point, unchanged in format —
    `test_identity_stage5.py`'s `_RESET_TOKEN_RE` parses this exact
    string out of `caplog`."""
    logger.info(
        "password reset email (console-log stand-in, open item #8): "
        "to=%s token=%s",
        to_email,
        token,
    )


async def deliver_verification_email(to_email: str, token: str) -> None:
    """Delivery point called from `UserManager.on_after_request_verify`.

    Sends real mail when SMTP is configured; otherwise (or if the send
    throws) logs the same stand-in line Stage 4 always has, so the token
    is never silently lost and local/test environments need no SMTP
    server at all.
    """
    if not _smtp_configured():
        _log_verification_stand_in(to_email, token)
        return

    verify_url = _build_auth_url("/auth/verify-email", token)
    text_body, html_body = _render_link_email(
        "Confirm your email address by clicking the button below:",
        "Click here to verify your email",
        verify_url,
        "If you didn't create this account, you can ignore this email.",
    )

    try:
        await _send(to_email, "Verify your email", text_body, html_body)
        logger.info("verification email sent via SMTP: to=%s", to_email)
    except Exception:
        logger.exception(
            "verification email SMTP send failed, falling back to "
            "console-log stand-in: to=%s",
            to_email,
        )
        _log_verification_stand_in(to_email, token)


async def deliver_password_reset_email(to_email: str, token: str) -> None:
    """Delivery point called from `UserManager.on_after_forgot_password`.

    Same configured-vs-fallback shape as `deliver_verification_email`
    above — see that function and this module's docstring for why.
    """
    if not _smtp_configured():
        _log_reset_stand_in(to_email, token)
        return

    reset_url = _build_auth_url("/auth/reset-password", token)
    text_body, html_body = _render_link_email(
        "Reset your password by clicking the button below:",
        "Click here to reset your password",
        reset_url,
        "If you didn't request this, you can ignore this email — your password will not change.",
    )

    try:
        await _send(to_email, "Reset your password", text_body, html_body)
        logger.info("password reset email sent via SMTP: to=%s", to_email)
    except Exception:
        logger.exception(
            "password reset email SMTP send failed, falling back to "
            "console-log stand-in: to=%s",
            to_email,
        )
        _log_reset_stand_in(to_email, token)
