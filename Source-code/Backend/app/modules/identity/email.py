"""Real SMTP delivery for the Stage 4 verification email.

Open item #8 (`Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` §9): "a real provider (SMTP, Resend
or similar) is still open and must be decided before this ships to
anyone outside the dev console." Decision made here: generic SMTP over
STARTTLS (`smtp_host`/`smtp_port`, not a provider-specific `service:
"gmail"` shortcut) — Gmail's App-Password flow speaks this, and so does
any other STARTTLS provider, so swapping providers later is a settings
change, not a code change.

Async, not the stdlib `smtplib` directly: `UserManager.
on_after_request_verify` (`manager.py`) is awaited in-line, inside the
request's own event loop, before `register`/`verify-email/send` returns
a response — a blocking `smtplib` call there would stall that worker for
every call until the SMTP round trip finishes. `aiosmtplib` does the
same AUTH LOGIN/STARTTLS handshake without blocking the loop.

Falls back to the exact console-log stand-in Stage 4 shipped with
whenever `smtp_host`/`smtp_user` aren't set, and again if a configured
send actually fails. This is deliberate, not a leftover: it is what
keeps local dev and `test_identity_stage4.py` (caplog-based, no SMTP
server available, asserts on this exact log format) passing unchanged —
Axiom 5/6, nothing here may touch the already-passing Stage 4 suite —
and it means an SMTP outage degrades a verification send instead of
500-ing the request that triggered it (the token is still recoverable
from the log, and `verify-email/send` can be retried).
"""

import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import get_settings

logger = logging.getLogger("app.identity.email")

settings = get_settings()


def _smtp_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_user)


def _log_stand_in(to_email: str, token: str) -> None:
    """The original Stage 4 delivery point, unchanged in format —
    `test_identity_stage4.py::_extract_token` parses this exact string
    out of `caplog`."""
    logger.info(
        "verification email (console-log stand-in, open item #8): "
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
        _log_stand_in(to_email, token)
        return

    message = EmailMessage()
    message["From"] = settings.email_from or settings.smtp_user
    message["To"] = to_email
    message["Subject"] = "Verify your email"
    message.set_content(
        "Confirm your email address by submitting this token to "
        f"POST /api/identity/verify-email/confirm:\n\n{token}\n\n"
        "If you didn't create this account, you can ignore this email."
    )

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user,
            password=settings.smtp_pass,
            start_tls=True,
        )
        logger.info("verification email sent via SMTP: to=%s", to_email)
    except Exception:
        logger.exception(
            "verification email SMTP send failed, falling back to "
            "console-log stand-in: to=%s",
            to_email,
        )
        _log_stand_in(to_email, token)
