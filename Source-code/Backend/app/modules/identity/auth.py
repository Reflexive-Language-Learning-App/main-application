"""Session transport and strategy for the `cookie` auth backend.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` (§3, §9 open decision #5).

`login-and-sessions.md` §3 requires an opaque, DB-backed, revocable
session token — `DatabaseStrategy` is exactly that (verified directly
in `fastapi_users/authentication/strategy/db/strategy.py`): it generates
the token with `secrets.token_urlsafe()`, inserts a row, and
`destroy_token()` issues a real `DELETE` on logout.

Paired with `CookieTransport` (verified in
`fastapi_users/authentication/transport/cookie.py`), which natively
supports `HttpOnly`, `Secure`, and `SameSite=None` — the setting
`pre_implementation_decisions.md` §4 and `login-and-sessions.md` §7
require for the Vercel/Render cross-origin split. Proving that cookie
actually survives the real cross-origin round trip is Stage 2, not this
one; Stage 1 only needs the backend wired and working over `localhost`.

**Real simplification, stated plainly (doc §3):** this is a *single*
opaque token validated by a DB read on every request — not the
proposal's separate short-lived in-memory access token plus long-lived
refresh token. That access/refresh split is a deliberate later upgrade
(doc §7), not something lost by omission.
"""

import hashlib
from datetime import datetime
from typing import Any

from fastapi import Depends
from fastapi_users.authentication import AuthenticationBackend, CookieTransport
from fastapi_users.authentication.strategy.db import DatabaseStrategy
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyAccessTokenDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity.models import AccessToken


def hash_token(raw_token: str) -> str:
    """sha256 hex digest of a raw session token.

    The raw token is 256 bits of `secrets.token_urlsafe()` randomness
    (doc §9 #5) — nothing to brute-force, so a fast hash is correct here
    and a slow one (Argon2 etc.) would only add cost to every request.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class HashedAccessTokenDatabase(SQLAlchemyAccessTokenDatabase[AccessToken]):
    """Hashes on write, looks up by hash on read (doc §9 #5).

    The base adapter stores and queries by the raw `token` column
    value. This override hashes the incoming raw token before every
    write or read, so the table only ever holds `sha256(token)` — a
    DB-dump/backup leak doesn't expose live sessions directly.

    `write_token()` (in `DatabaseStrategy`) returns `access_token.token`
    as the value set in the cookie, so `create()` must still hand back
    the *raw* token to its caller even though the hash is what's
    persisted. The created row is expunged from the session before that
    attribute is set back to the raw value, so the swap is never
    flushed to the database.
    """

    async def get_by_token(
        self, token: str, max_age: datetime | None = None
    ) -> AccessToken | None:
        return await super().get_by_token(hash_token(token), max_age)

    async def create(self, create_dict: dict[str, Any]) -> AccessToken:
        raw_token = create_dict["token"]
        hashed_dict = {**create_dict, "token": hash_token(raw_token)}
        access_token = await super().create(hashed_dict)
        self.session.expunge(access_token)
        access_token.token = raw_token
        return access_token


async def get_access_token_db(
    session: AsyncSession = Depends(get_async_session),
):
    yield HashedAccessTokenDatabase(session, AccessToken)


cookie_transport = CookieTransport(
    cookie_name="reflexive_session",
    cookie_max_age=60 * 60 * 24 * 30,  # revocation, not expiry, is the real control
    cookie_secure=True,
    cookie_samesite="none",  # pre_implementation_decisions.md §4 — proven in Stage 2
)


def get_database_strategy(
    access_token_db: HashedAccessTokenDatabase = Depends(get_access_token_db),
) -> DatabaseStrategy:
    return DatabaseStrategy(access_token_db, lifetime_seconds=None)


auth_backend = AuthenticationBackend(
    name="cookie",
    transport=cookie_transport,
    get_strategy=get_database_strategy,
)
