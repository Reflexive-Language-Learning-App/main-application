"""User database adapter and `UserManager`.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md`.

Password hashing needs no action here (doc §4): `fastapi-users`' default
`PasswordHelper` already uses `pwdlib` with Argon2id primary / bcrypt
fallback, the same stack `fastapi/full-stack-fastapi-template` uses.

The `zxcvbn` strength override (`registration.md` §4, doc §4 and §9 #6)
is Stage 3 scope, not this stage — `validate_password` is intentionally
left at the library default here.
"""

from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import Depends
from fastapi_users import BaseUserManager, UUIDIDMixin
from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_async_session
from app.modules.identity.models import OAuthAccount, User

if TYPE_CHECKING:
    from fastapi_users_db_sqlalchemy import SQLAlchemyUserDatabase as UserDB

settings = get_settings()


async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    yield SQLAlchemyUserDatabase(session, User, OAuthAccount)


class UserManager(UUIDIDMixin, BaseUserManager[User, UUID]):
    # Unused until Stage 4/5 (email verification, password reset) — the
    # base class requires these attributes regardless (doc §9, top note).
    reset_password_token_secret = settings.secret_key
    verification_token_secret = settings.secret_key


async def get_user_manager(user_db: "UserDB" = Depends(get_user_db)):
    yield UserManager(user_db)
