"""Reflexive account email. Inline HTML, plain text and SMTP or Resend delivery.

Set ENVIRONMENT=production and FRONTEND_URL to the public HTTPS origin
when deploying. Local development and tests retain the console fallback.
"""

import html
import logging
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from urllib.parse import urlencode, urlsplit

import aiosmtplib
import httpx
from fastapi_users import BaseUserManager

from app.core.config import get_settings

logger = logging.getLogger("app.identity.email")
settings = get_settings()


@dataclass(frozen=True)
class _Mail:
    subject: str
    path: str
    preview: str
    category: str
    heading: str
    intro: str
    action: str
    notice: str
    lifetime: int


_VERIFY = _Mail(
    subject="Verify your email",
    path="/auth/verify-email",
    preview="Confirm your email to finish setting up your Reflexive account.",
    category="Account setup",
    heading="Welcome to Reflexive.",
    intro="Verify your email address to finish setting up your account and start your first lesson.",
    action="Click here to verify your email",
    notice="If you didn’t create a Reflexive account, you can ignore this email.",
    lifetime=BaseUserManager.verification_token_lifetime_seconds,
)
_RESET = _Mail(
    subject="Reset your password",
    path="/auth/reset-password",
    preview="Use this private link to choose a new password for Reflexive.",
    category="Account security",
    heading="Reset your password",
    intro="We received a request to reset your Reflexive password. Use the button below to choose a new one.",
    action="Click here to reset your password",
    notice="If you didn’t request a reset, ignore this email. Your password will stay the same.",
    lifetime=BaseUserManager.reset_password_token_lifetime_seconds,
)


def _build_auth_url(path: str, token: str) -> str:
    base = settings.frontend_url.rstrip("/")
    return f"{base}{path}?{urlencode({'token': token})}"


def _expiry(seconds: int) -> str:
    for size, unit in ((3600, "hour"), (60, "minute"), (1, "second")):
        if seconds % size == 0:
            count = seconds // size
            return f"{count} {unit}{'s' if count != 1 else ''}"
    raise ValueError("Expected an integral email token lifetime")


def _render_link_email(mail: _Mail, url: str) -> tuple[str, str]:
    """Table layout and inline styles keep the message usable without CSS in head."""
    expiry = f"This link expires in {_expiry(mail.lifetime)}."
    text = (
        f"Reflexive | {mail.category}\n\n{mail.heading}\n\n{mail.intro}\n\n"
        f"{mail.action}\n{url}\n\n{expiry} Please keep this link private.\n\n"
        f"{mail.notice}\n\nReflexive Language Learning"
    )
    link = html.escape(url, quote=True)
    # All copy comes from the two constants above. The only dynamic HTML is
    # the escaped URL and the duration derived from the token issuer.
    body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>{mail.subject} | Reflexive</title>
  <style>
    table {{ border-spacing:0; mso-table-lspace:0; mso-table-rspace:0 }}
    @media screen and (max-width:520px) {{
      .outer {{ padding:16px 10px !important }}
      .pad {{ padding:26px 20px !important }}
      .brand {{ padding:20px !important }}
      .headline {{ font-size:26px !important; line-height:32px !important }}
      .button {{ width:100% !important }}
    }}
    @media (prefers-color-scheme:dark) {{
      .canvas {{ background-color:#10152b !important }}
      .card {{ background-color:#1d2444 !important; border-color:#384266 !important }}
      .headline,.copy {{ color:#f2f4ff !important }}
      .label,.url {{ color:#c4bcff !important }}
      .muted {{ color:#bdc7e6 !important }}
      .rule {{ border-color:#414b70 !important }}
    }}
  </style>
</head>
<body class="canvas" style="margin:0;padding:0;background-color:#f2f4fa">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all">{mail.preview}</div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="canvas"
         bgcolor="#f2f4fa" style="table-layout:fixed;font-family:Arial,Helvetica,sans-serif">
    <tr><td class="outer" align="center" style="padding:40px 16px">
      <!--[if mso]><table role="presentation" width="560"><tr><td><![endif]-->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#ffffff"
             class="card" style="max-width:560px;table-layout:fixed;border:1px solid #dfe3ef;border-radius:18px">
        <tr><td class="brand" bgcolor="#141a33" style="border-radius:17px 17px 0 0;padding:24px 36px">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
            <tr>
              <td width="36" height="36" align="center" bgcolor="#594ae5" aria-hidden="true"
                  style="color:#ffffff;border-radius:10px;font:bold 24px Arial">R</td>
              <td style="padding-left:10px;color:#ffffff;font:bold 22px Arial;letter-spacing:-0.6px">Reflexive</td>
              <td align="right" aria-hidden="true">
                <table role="presentation" cellpadding="0" cellspacing="0"><tr>
                  <td width="16" height="6" bgcolor="#6558ff" style="border-radius:4px;font-size:1px">&nbsp;</td>
                  <td width="5"></td>
                  <td width="16" bgcolor="#a59bff" style="border-radius:4px;font-size:1px">&nbsp;</td>
                  <td width="5"></td>
                  <td width="16" bgcolor="#83f0d6" style="border-radius:4px;font-size:1px">&nbsp;</td>
                </tr></table>
              </td>
            </tr>
          </table>
        </td></tr>
        <tr><td class="pad" align="left" style="padding:36px;font-family:Arial,Helvetica,sans-serif">
          <p class="label" style="margin:0 0 10px;color:#5142c6;font-size:12px;line-height:18px;font-weight:bold;letter-spacing:1.4px;text-transform:uppercase">{mail.category}</p>
          <h1 class="headline" style="margin:0 0 14px;color:#171d37;font-size:31px;line-height:38px;letter-spacing:-0.9px">{mail.heading}</h1>
          <p class="copy" style="margin:0 0 24px;color:#414967;font-size:16px;line-height:25px">{mail.intro}</p>
          <table role="presentation" class="button" cellpadding="0" cellspacing="0">
            <tr><td align="center" bgcolor="#5142da" style="border-radius:9px;mso-padding-alt:14px 22px">
              <a href="{link}" style="display:block;padding:14px 22px;color:#ffffff;text-decoration:none;font:bold 15px/21px Arial,Helvetica,sans-serif">{mail.action}</a>
            </td></tr>
          </table>
          <p class="muted" style="margin:14px 0 25px;color:#59627d;font-size:14px;line-height:21px">{expiry} Please keep this link private.</p>
          <div class="rule" style="border-top:1px solid #e2e6f0;padding-top:22px">
            <p class="muted" style="margin:0 0 7px;color:#59627d;font-size:14px;line-height:21px">Button not working? Copy this link into your browser.</p>
            <a class="url" href="{link}" style="display:block;color:#5142c6;font:13px/19px Arial,Helvetica,sans-serif;word-break:break-all;overflow-wrap:anywhere;text-decoration:underline">{link}</a>
          </div>
        </td></tr>
      </table>
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px">
        <tr><td align="center" class="muted" style="padding:20px 14px 8px;color:#59627d;font:13px/20px Arial,Helvetica,sans-serif">
          {mail.notice}
          <p style="margin:10px 0 0;font-weight:bold">Reflexive Language Learning</p>
        </td></tr>
      </table>
      <!--[if mso]></td></tr></table><![endif]-->
    </td></tr>
  </table>
</body>
</html>"""
    return text, body


async def _send(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    message = EmailMessage()
    message["From"] = settings.email_from or settings.smtp_user
    message["To"] = to_email
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=False, usegmt=True)
    message["Message-ID"] = make_msgid(domain=message["From"].addresses[0].domain)
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")
    await aiosmtplib.send(
        message,
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_user,
        password=settings.smtp_pass,
        start_tls=True,
        timeout=15,
    )


async def _send_resend(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key.get_secret_value()}"},
            json={"from": settings.email_from, "to": [to_email], "subject": subject,
                  "text": text_body, "html": html_body},
        )
        response.raise_for_status()
        if not response.json().get("id"):
            raise ValueError("Missing email receipt")


async def _deliver(mail: _Mail, to_email: str, token: str) -> None:
    local = settings.environment.lower() in {"development", "test", "testing"} and (
        urlsplit(settings.frontend_url).hostname in {"localhost", "127.0.0.1", "::1"}
    )
    if settings.email_provider == "resend":
        text, body = _render_link_email(mail, _build_auth_url(mail.path, token))
        try:
            await _send_resend(to_email, mail.subject, text, body)
        except Exception as exc:
            # Keep public auth responses generic. Never log payloads or provider bodies.
            logger.error("Resend failed for %s (%s)", mail.category, type(exc).__name__)
        else:
            logger.info("Resend accepted %s email", mail.category)
        return

    if settings.smtp_host and settings.smtp_user:
        url = _build_auth_url(mail.path, token)
        text, body = _render_link_email(mail, url)
        try:
            await _send(to_email, mail.subject, text, body)
        except Exception as exc:
            # SMTP exceptions can include recipient addresses or message content.
            logger.error("SMTP delivery failed for %s (%s)", mail.category, type(exc).__name__)
        else:
            logger.info("SMTP delivered %s email", mail.category)
            return
    else:
        logger.warning("SMTP unconfigured for %s", mail.category)

    if local:
        # Stage 4 and 5 console fixtures depend on these exact local formats.
        kind = "verification" if mail is _VERIFY else "password reset"
        logger.info(
            "%s email (console-log stand-in, open item #8): to=%s token=%s",
            kind, to_email, token,
        )


async def deliver_verification_email(to_email: str, token: str) -> None:
    await _deliver(_VERIFY, to_email, token)


async def deliver_password_reset_email(to_email: str, token: str) -> None:
    await _deliver(_RESET, to_email, token)
