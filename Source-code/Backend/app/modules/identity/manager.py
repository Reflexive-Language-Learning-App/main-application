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
"""

from typing import TYPE_CHECKING
from uuid import UUID

import zxcvbn
from fastapi import Depends
from fastapi_users import BaseUserManager, UUIDIDMixin, exceptions, models, schemas
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_async_session
from app.modules.identity.models import OAuthAccount, User

if TYPE_CHECKING:
    from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase as UserDB

settings = get_settings()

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
    # Unused until Stage 4/5 (email verification, password reset) — the
    # base class requires these attributes regardless (doc §9, top note).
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


async def get_user_manager(user_db: "UserDB" = Depends(get_user_db)):
    yield UserManager(user_db)
