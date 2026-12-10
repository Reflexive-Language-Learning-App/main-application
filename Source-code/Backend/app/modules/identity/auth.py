"""Session transport and strategy for the `bearer` auth backend.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` (§3, §9 open decision #5) built this
on `CookieTransport`. **Updated 2026-12-10 (§12):** the transport is now
`BearerTransport`, not `CookieTransport` — see §12 for the full
rationale. In short: WebKit's Intelligent Tracking Prevention blocks
*all* third-party cookies unconditionally, with no exception for
`SameSite=None; Secure` (https://webkit.org/blog/10218/), so no
cookie-flag combination can make a cross-site session cookie survive in
Safari. `BearerTransport` sends the same opaque session token as an
`Authorization: Bearer <token>` header instead — a header the frontend
attaches explicitly (`lib/api/client.ts`), not an ambient credential the
browser decides whether to carry — which sidesteps third-party-cookie
blocking entirely rather than working around it per browser.

`login-and-sessions.md` §3 requires an opaque, DB-backed, revocable
session token — `DatabaseStrategy` is exactly that (verified directly
in `fastapi_users/authentication/strategy/db/strategy.py`): it generates
the token with `secrets.token_urlsafe()`, inserts a row, and
`destroy_token()` issues a real `DELETE` on logout. **This did not
change** — only the transport carrying that same opaque token changed,
from a cookie to a header. The access-token table, its hashing (§9 #5),
and real server-side revocation on logout are identical to Stage 1.

**Updated again, same day (§12):** the access/refresh split doc §3 and
§7 deferred as "a deliberate later upgrade" is now built —
`app/modules/identity/tokens.py` adds a rotating refresh token on top of
this same `AccessToken` table, and this module's own `lifetime_seconds`
below is no longer `None`. The token this file issues is specifically
the *access* half of that pair now, not the single long-lived session
token Stage 1 originally built.
"""

import hashlib
from datetime import datetime
from typing import Any

from fastapi import Depends
from fastapi_users.authentication import AuthenticationBackend, BearerTransport
from fastapi_users.authentication.strategy.db import DatabaseStrategy
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyAccessTokenDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_async_session
from app.modules.identity.models import AccessToken

# login-and-sessions.md §4's proposed 15 min, carried over unchanged by
# §12's transport swap. Lives here, not in `tokens.py`, because this is
# the literal value `DatabaseStrategy.lifetime_seconds` below enforces;
# `tokens.py` imports it from here (never the reverse — `tokens.py`
# already needs `hash_token`, below, so making it depend on this module
# too keeps the dependency one-directional instead of circular).
ACCESS_TOKEN_LIFETIME_SECONDS = 15 * 60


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


bearer_transport = BearerTransport(
    tokenUrl="api/identity/login",  # OpenAPI docs only — the frontend never redirects here
)


def get_database_strategy(
    access_token_db: HashedAccessTokenDatabase = Depends(get_access_token_db),
) -> DatabaseStrategy:
    # §12 (2026-12-10): a fixed, short lifetime — not `None` — now that
    # this token is the *access* half of an access+refresh pair
    # (`tokens.py`). `DatabaseStrategy.read_token` already enforces this
    # as an absolute age check against `created_at` (verified in
    # `fastapi_users/authentication/strategy/db/strategy.py`); nothing
    # else here needs to change for that enforcement to apply.
    return DatabaseStrategy(
        access_token_db, lifetime_seconds=ACCESS_TOKEN_LIFETIME_SECONDS
    )


auth_backend = AuthenticationBackend(
    name="bearer",
    transport=bearer_transport,
    get_strategy=get_database_strategy,
)
