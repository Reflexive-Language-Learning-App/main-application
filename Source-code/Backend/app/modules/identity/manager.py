"""User database adapter and `UserManager`.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md`.

Password hashing needs no action here (doc §4): `fastapi-users`' default
`PasswordHelper` already uses `pwdlib` with Argon2id primary / bcrypt
fallback, the same stack `fastapi/full-stack-fastapi-template` uses.

Stage 3 (doc §4, §9 #6; `registration.md` §4): `validate_password` below
is the override that was intentionally left at the library default
through Stage 1 — `BaseUserManager.validate_password` is called from
`create()` (register) and from `_update()` whenever `password` is in the
update dict (password change / `reset_password()`), so one override
here covers all three call sites, not just registration.

Stage 4 (doc §7, §9 #8; `email-verification.md`): email verification.
`request_verify()`/`verify()` are the library's own stateless-JWT
mechanism (doc §7 "Accept default for V1" row) — not `email-
verification.md` §4's custom magic-code design, which was written
against a hand-rolled flow this project isn't building. The three hooks
below (`on_after_register`, `on_after_request_verify`, `on_after_verify`)
are all no-ops in `BaseUserManager`; overriding them is the entire
Stage 4 surface on the manager side:

- `on_after_register` calls `request_verify()` itself so a new
  email/password account gets its first verification token the moment
  it's created (`email-verification.md`'s header: "registration.md
  triggers the initial verification send") — `fastapi-users` does not
  do this automatically; the base register router only creates the
  user.
- `on_after_request_verify` / `on_after_verify` are the delivery point.
  Open item #8 (doc §9): no email provider is chosen yet, so both log
  the token/outcome via the standard `logging` module instead of
  sending real email — loud enough to read in a dev console, and
  `caplog`-testable, without `print()`.

Stage 5 (doc §7, §9 #8; `password-reset.md`): password reset. Same
shape as Stage 4 — the library's own stateless-JWT `forgot_password()`/
`reset_password()` (doc §7 "Accept default for V1"), with three hooks:

- `on_after_forgot_password` is the delivery point: the same console-
  log stand-in as verification (open item #8), on the same logger.
- `on_after_reset_password` revokes every session the user has
  (`tokens.revoke_all_sessions_for_user`) — doc §7's "Sessions after
  password reset/change" row. The library never touches the token
  tables itself.
- `on_after_update` does the same when `password` is in the update
  dict. Nothing calls `update()` yet (`users/me` is Stage 6); it is
  here so the rule exists before that route does. Note it ends the
  caller's own session too — whether a self-service password change
  should keep the current session is a Stage 6 decision.

§12 (updated 2026-12-10): `on_after_login` mints the refresh half of
the access+refresh pair (`tokens.py`) and splices it into the response
`BearerTransport.get_login_response` already built, rather than a
second `/login` route re-implementing `UserManager.authenticate()` and
`strategy.write_token()` — both already verified-correct in the
library (`auth.py`'s own citations), so duplicating them risks drift
for no benefit (Axiom 4). This is the one documented hook
(`fastapi_users/manager.py`, read directly) that runs after a
successful login and is handed that response before it's returned.
"""

import json
import logging
from typing import TYPE_CHECKING
from uuid import UUID

import zxcvbn
from fastapi import Depends, Request, Response
from fastapi_users import BaseUserManager, UUIDIDMixin, exceptions, models, schemas
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_async_session
from app.modules.identity import tokens
from app.modules.identity.email import (
    deliver_password_reset_email,
    deliver_verification_email,
)
from app.modules.identity.models import OAuthAccount, User

if TYPE_CHECKING:
    from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase as UserDB

settings = get_settings()

logger = logging.getLogger("app.identity.email")

# registration.md §4: score-based (zxcvbn), not rule-based — "Passw0rd!"
# satisfies any fixed rule set and cracks in seconds; a long plain-English
# passphrase with no digits/symbols is stronger and should pass. Adopted
# threshold is score >= 3 out of 4 (0-4 scale); below that is rejected.
_MIN_ZXCVBN_SCORE = 3

# Implementation doc §4: "cap passwords at 128 characters" -- an app-level
# DoS guard independent of zxcvbn's own default (`max_length=72`, verified
# directly in `zxcvbn/__init__.py`): without passing this explicitly,
# a password between 73 and 128 characters would raise an unhandled
# ValueError (500) inside zxcvbn.zxcvbn() instead of a clean 400.
_MAX_PASSWORD_LENGTH = 128


async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, User, OAuthAccount)


class UserManager(UUIDIDMixin, BaseUserManager[User, UUID]):
    # Stage 4 (verification) and Stage 5 (reset) tokens. Separate JWT
    # audiences keep one kind from being accepted as the other. Reset
    # tokens live 1 hour (library default, `password-reset.md`).
    reset_password_token_secret = settings.secret_key
    verification_token_secret = settings.secret_key

    async def validate_password(
        self, password: str, user: "schemas.UC | models.UP"
    ) -> None:
        if len(password) > _MAX_PASSWORD_LENGTH:
            raise exceptions.InvalidPasswordException(
                reason=f"Password must be no more than {_MAX_PASSWORD_LENGTH} characters."
            )

        # `user_inputs`: penalize passwords built from the account's own
        # email (e.g. the local part) rather than scoring them as if that
        # context didn't exist — both UserCreate (register) and User
        # (update/reset) expose `.email`.
        result = zxcvbn.zxcvbn(
            password, user_inputs=[user.email], max_length=_MAX_PASSWORD_LENGTH
        )

        if result["score"] < _MIN_ZXCVBN_SCORE:
            raise exceptions.InvalidPasswordException(
                reason="That password is too easy to guess. Try a longer, less common phrase."
            )

    async def on_after_register(
        self, user: User, request: Request | None = None
    ) -> None:
        """Send the first verification token immediately on sign-up.

        `email-verification.md`'s header names `registration.md` as the
        trigger for the initial send; `fastapi-users`' own register
        router never calls `request_verify()` on its own, so without
        this override a freshly-registered account would sit unverified
        with no token ever issued until the user separately hits
        `verify-email/send`.
        """
        await self.request_verify(user, request)

    async def on_after_request_verify(
        self, user: User, token: str, request: Request | None = None
    ) -> None:
        """Delivery point for the verification token (doc §9 #8).

        Open item #8 resolved: real SMTP via `identity/email.py`
        (`deliver_verification_email`) when `smtp_host`/`smtp_user` are
        set, falling back to the original console-log stand-in otherwise
        — see that module's docstring for why the fallback lives there
        now instead of here. The token/url shape downstream is
        unchanged either way.
        """
        await deliver_verification_email(user.email, token)

    async def on_after_verify(self, user: User, request: Request | None = None) -> None:
        """Confirms the flip for the dev console; no email is sent on
        success per the wire contract (`email-verification.md` §6 only
        documents a `200` response, not a follow-up notification)."""
        logger.info("email verified: user_id=%s email=%s", user.id, user.email)

    async def on_after_forgot_password(
        self, user: User, token: str, request: Request | None = None
    ) -> None:
        """Delivery point for the reset token (doc §9 #8).

        Open item #8 resolved the same way as `on_after_request_verify`
        above: real SMTP via `identity/email.py`
        (`deliver_password_reset_email`) when configured, falling back
        to the original console-log stand-in otherwise.
        """
        await deliver_password_reset_email(user.email, token)

    async def on_after_reset_password(
        self, user: User, request: Request | None = None
    ) -> None:
        session: AsyncSession = self.user_db.session  # type: ignore[attr-defined]
        await tokens.revoke_all_sessions_for_user(session, user.id)
        logger.info("password reset: user_id=%s email=%s, all sessions revoked", user.id, user.email)

    async def on_after_update(
        self, user: User, update_dict: dict, request: Request | None = None
    ) -> None:
        if "password" in update_dict:
            session: AsyncSession = self.user_db.session  # type: ignore[attr-defined]
            await tokens.revoke_all_sessions_for_user(session, user.id)
        if "email" in update_dict:
            # Stage 6 (account.py's own docstring): `_update()` already
            # reset `is_verified` to `False` for us when the email
            # actually changed (the library's own `BaseUserManager.
            # _update`, verified directly) — this is the delivery point,
            # same console-log stand-in as registration's first send
            # (`on_after_register` above), now aimed at the *new*
            # address so the owner, not whoever is at the old one, is
            # the one who can prove it. Guarded the same way `verify-
            # email/send` is: a no-op "change" to the caller's own
            # current (already-verified) address must not 500 just
            # because there is nothing new to verify.
            try:
                await self.request_verify(user, request)
            except exceptions.UserAlreadyVerified:
                pass

    async def on_after_login(
        self,
        user: User,
        request: Request | None = None,
        response: Response | None = None,
    ) -> None:
        """Mints the refresh token and adds it to the login response
        body (§12, module docstring above explains why this hook and
        not a second route).

        `response` is a `JSONResponse` whose `.body` is already the
        encoded `{"access_token", "token_type"}` bytes
        `BearerTransport.get_login_response` built (verified directly
        against `fastapi_users/authentication/transport/bearer.py`) —
        decoding it back out, rather than threading the raw access
        token through some other path, is what lets this stay a single
        small hook instead of a parallel login implementation.

        `response` can be `None` per the base class's own signature
        (`fastapi_users/manager.py`) — nothing currently calls
        `on_after_login` without one, but this guards against a future
        caller that does, rather than letting a `None.body` access
        throw somewhere unrelated to what actually went wrong.
        """
        # Cookie logins (`session.py`) build their own refresh cookie and
        # hand over a body-less 204 — nothing for this hook to splice into.
        if response is None or not response.body:
            return

        body: dict[str, str] = json.loads(bytes(response.body))
        access_token = body["access_token"]

        session: AsyncSession = self.user_db.session  # type: ignore[attr-defined]
        refresh_token = await tokens.issue_refresh_family(session, user.id, access_token)

        body["refresh_token"] = refresh_token
        new_body = json.dumps(body).encode("utf-8")
        response.body = new_body
        response.headers["content-length"] = str(len(new_body))


async def get_user_manager(user_db: "UserDB" = Depends(get_user_db)):
    yield UserManager(user_db)
