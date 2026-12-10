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

**Hybrid (2026-12-11):** the cookie backend from commit `8d92e62` (the
last pure-cookie Stage 1/2 state) is restored *alongside* the bearer
backend, not instead of it. Both share the one `DatabaseStrategy` and
the one hashed `AccessToken` table, so "which transport carries this
session" is purely a question of how the same opaque token reaches the
server. Bearer stays the default and the only thing that works in
browsers that block third-party cookies (WebKit/Safari — §12). Cookie is
the opt-in "extra security" transport (Settings page): an `HttpOnly`
cookie is unreachable by injected JS, which is the one thing a
`sessionStorage`-held bearer token can never promise (see the residual-
risk note in `tokens.py`). `routes.py` registers both backends with
`FastAPIUsers`, which accepts whichever credential a request carries.
"""

import base64
import hashlib
import hmac
from datetime import datetime
from typing import Any

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    CookieTransport,
)
from fastapi_users.authentication.strategy.db import DatabaseStrategy
from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyAccessTokenDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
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


# Marks a token as belonging to a "both" (cookie + bearer) session. `.` is
# outside `secrets.token_urlsafe()`'s alphabet, so the prefix can never be
# confused with the start of a real random token. The marker is part of
# the hashed value, so it cannot be added or stripped without invalidating
# the token.
BOUND_PREFIX = "b."


class _TokenKindStrategy(DatabaseStrategy):
    """`DatabaseStrategy` that only reads tokens of its own kind.

    Every backend shares one `AccessToken` table, so without this a
    "both"-mode cookie value would *also* authenticate on the plain
    cookie backend — letting someone who holds only the cookie skip the
    bearer half entirely (a downgrade). Plain strategies therefore refuse
    `b.`-prefixed tokens, and the bound strategy accepts nothing else.
    """

    bound = False

    async def read_token(self, token, user_manager):  # type: ignore[override]
        if token is None or token.startswith(BOUND_PREFIX) != self.bound:
            return None
        return await super().read_token(token, user_manager)


class PlainStrategy(_TokenKindStrategy):
    bound = False


def bearer_proof(access_token_raw: str) -> str:
    """The bearer half of a "both" session: HMAC(secret, cookie token).

    Derived, not stored, so no migration is needed and the table still
    holds exactly one hashed token per session. One-way: a stolen bearer
    value reveals nothing about the HttpOnly cookie token it was derived
    from, and the cookie token alone is useless without this value.
    Consequence worth knowing: rotating `SECRET_KEY` invalidates every
    "both" session (cookie-only and bearer-only sessions are unaffected).
    """
    key = get_settings().secret_key.encode("utf-8")
    digest = hmac.new(
        key, b"reflexive-bearer-binding:" + access_token_raw.encode("utf-8"), hashlib.sha256
    ).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def split_credential(presented: str) -> str:
    """The raw access token inside whatever `current_user_token` returned.

    Plain backends return the token itself; the "both" backend returns
    `"<cookie token> <bearer proof>"` (see `_BoundCredentialScheme`).
    Anything that needs the DB token (logout, switch) goes through here.
    """
    return presented.partition(" ")[0]


class BoundStrategy(_TokenKindStrategy):
    bound = True

    def _create_access_token_dict(self, user):  # type: ignore[override]
        data = super()._create_access_token_dict(user)
        data["token"] = BOUND_PREFIX + data["token"]
        return data

    async def read_token(self, token, user_manager):  # type: ignore[override]
        if token is None:
            return None
        access, _, presented_proof = token.partition(" ")
        # Cheap, DB-free check first; constant-time either way.
        if not hmac.compare_digest(
            presented_proof.encode("utf-8"), bearer_proof(access).encode("utf-8")
        ):
            return None
        return await super().read_token(access, user_manager)

    async def destroy_token(self, token, user):  # type: ignore[override]
        await super().destroy_token(split_credential(token), user)


def get_database_strategy(
    access_token_db: HashedAccessTokenDatabase = Depends(get_access_token_db),
) -> DatabaseStrategy:
    # §12 (2026-12-10): a fixed, short lifetime — not `None` — now that
    # this token is the *access* half of an access+refresh pair
    # (`tokens.py`). `DatabaseStrategy.read_token` already enforces this
    # as an absolute age check against `created_at` (verified in
    # `fastapi_users/authentication/strategy/db/strategy.py`); nothing
    # else here needs to change for that enforcement to apply.
    return PlainStrategy(
        access_token_db, lifetime_seconds=ACCESS_TOKEN_LIFETIME_SECONDS
    )


def get_bound_strategy(
    access_token_db: HashedAccessTokenDatabase = Depends(get_access_token_db),
) -> DatabaseStrategy:
    return BoundStrategy(
        access_token_db, lifetime_seconds=ACCESS_TOKEN_LIFETIME_SECONDS
    )


auth_backend = AuthenticationBackend(
    name="bearer",
    transport=bearer_transport,
    get_strategy=get_database_strategy,
)


# --- Cookie backend (restored from 8d92e62, hybrid 2026-12-11) -----------

# Names/paths are module constants so `session.py` sets, reads and clears
# exactly the cookies this transport reads — one source of truth.
SESSION_COOKIE_NAME = "reflexive_session"  # same name as the pre-bearer cookie
REFRESH_COOKIE_NAME = "reflexive_refresh"
# The refresh cookie is only ever sent to the cookie-refresh route, not
# to every API call — it is the more valuable of the two secrets.
REFRESH_COOKIE_PATH = "/api/identity/cookie"
PROBE_COOKIE_NAME = "reflexive_probe"

cookie_transport = CookieTransport(
    cookie_name=SESSION_COOKIE_NAME,
    # Differs from 8d92e62 (30 days, "revocation, not expiry, is the real
    # control"): the token this cookie carries is now the 15-minute
    # *access* half of an access+refresh pair (§12), so a longer-lived
    # cookie would only hold a token the server already rejects.
    cookie_max_age=ACCESS_TOKEN_LIFETIME_SECONDS,
    cookie_secure=True,
    cookie_samesite="none",  # cross-origin Vercel/Render split — unchanged from 8d92e62
)

cookie_backend = AuthenticationBackend(
    name="cookie",
    transport=cookie_transport,
    get_strategy=get_database_strategy,
)


class _BoundCredentialScheme(APIKeyCookie):
    """Yields a credential only when the request carries *both* halves.

    Returns `"<cookie token> <bearer>"`, or `None` if either is missing —
    so a request with just the cookie (forged cross-site, or an attacker
    who only got the cookie) or just the header (token lifted by XSS)
    never even reaches the strategy. A single space is a safe separator:
    neither half can contain one.
    """

    def __init__(self) -> None:
        super().__init__(name=SESSION_COOKIE_NAME, scheme_name="both", auto_error=False)

    async def __call__(self, request: Request) -> str | None:  # type: ignore[override]
        cookie = request.cookies.get(SESSION_COOKIE_NAME)
        scheme, _, bearer = request.headers.get("authorization", "").partition(" ")
        if not cookie or scheme.lower() != "bearer" or not bearer.strip():
            return None
        return f"{cookie} {bearer.strip()}"


bound_transport = CookieTransport(
    cookie_name=SESSION_COOKIE_NAME,
    cookie_max_age=ACCESS_TOKEN_LIFETIME_SECONDS,
    cookie_secure=True,
    cookie_samesite="none",
)
bound_transport.scheme = _BoundCredentialScheme()

# "Extra security": the cookie token (HttpOnly, unreadable by JS) AND a
# derived bearer value (`bearer_proof`) must both be presented.
bound_backend = AuthenticationBackend(
    name="both",
    transport=bound_transport,
    get_strategy=get_bound_strategy,
)
