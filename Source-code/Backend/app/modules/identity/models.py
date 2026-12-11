"""Identity ORM models — users, OAuth accounts, access tokens.

Stage 1 of `Documentation/Implementation/Identity & Auth — Initial
Implementation on fastapi-users.md` (§2, §3, §9 open decision #5).

`User` and `OAuthAccount` are `fastapi-users`' own base tables, verified
directly against its `examples/sqlalchemy-oauth/app/db.py` — plain
SQLAlchemy 2.0 Declarative, matching this backend's existing async
SQLAlchemy + asyncpg stack (not the SQLModel used by the
`fastapi/full-stack-fastapi-template` reference, which is a pattern
source only — see doc §11).

`is_guest` is the one column this schema adds beyond what `fastapi-users`
ships (`guest-account-migration.md` §3); guest *behavior* is Stage 8 and
is not implemented here — the column exists now purely to avoid a later
migration, per doc §10.

`AccessToken` stores `sha256(token)`, never the raw token (§9 #5): a
leaked DB backup must not expose live sessions directly. See
`app/modules/identity/auth.py` for the adapter that hashes on write and
looks up by hash on read.
"""

import uuid
from datetime import datetime

from fastapi_users.db import (
    SQLAlchemyBaseOAuthAccountTableUUID,
    SQLAlchemyBaseUserTableUUID,
)
from fastapi_users_db_sqlalchemy.access_token import (
    SQLAlchemyBaseAccessTokenTableUUID,
)
from fastapi_users_db_sqlalchemy.generics import GUID, TIMESTAMPAware, now_utc
from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class OAuthAccount(SQLAlchemyBaseOAuthAccountTableUUID, Base):
    """OAuth-linked accounts. No OAuth provider is wired until Stage 9 —
    the table exists now only because the base class ships for free
    alongside `User` and avoids a later migration (doc §10)."""


class User(SQLAlchemyBaseUserTableUUID, Base):
    """Provides `id`, `email`, `hashed_password`, `is_active`,
    `is_superuser`, `is_verified` from `SQLAlchemyBaseUserTableUUID`.

    `is_verified` stands in for `email-verification.md`'s
    `email_verified_at` as a boolean (doc §2) — add a real timestamp
    column only if a future policy needs the *when*, not just the
    *whether*; nothing in the milestone scope currently does.
    """

    is_guest: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    oauth_accounts: Mapped[list[OAuthAccount]] = relationship(
        "OAuthAccount", lazy="joined"
    )


class AccessToken(SQLAlchemyBaseAccessTokenTableUUID, Base):
    """Hashed session-token table backing `DatabaseStrategy` (§3, §9 #5).

    The base class defines `token` as `String(43)`, sized for the raw
    `secrets.token_urlsafe()` value. This table instead stores a sha256
    hex digest (64 chars) of that value under the same column name, so
    `SQLAlchemyAccessTokenDatabase`'s existing `token ==` lookup keeps
    working unmodified — only the *value* written/read differs, via the
    `HashedAccessTokenDatabase` adapter in `auth.py`.
    """

    token: Mapped[str] = mapped_column(String(length=64), primary_key=True)


class RefreshToken(Base):
    """Rotating refresh token for the access+refresh hybrid (§12, 2026-12-10).

    Not a fastapi-users base class — fastapi-users ships exactly one
    token concept (`AccessToken`, above); the short-lived-access +
    rotating-refresh split is this app's own addition on top of it, per
    RFC 10017 §6.3.2.3 ("OAuth 2.0 for Browser-Based Applications", Aug
    2026) and the RFC 9700 §4.14.2 refresh-token-rotation requirements it
    incorporates by reference. Hashed the same way as `AccessToken` (§9
    #5) — `token` here is `sha256(raw_token)`, never the raw value.

    `family_id` groups every token issued by one rotation chain, starting
    at login. `family_expires_at` is fixed at issuance and **never
    extended on rotation** (RFC 10017 §6.3.2.3's third MUST) — it bounds
    how long a single login can be silently refreshed before a real
    re-login is required, independent of how often the token rotates.
    `revoked_at` is set on every row in a family at once, the moment
    logout happens or reuse of an already-rotated token is detected
    (`app/modules/identity/tokens.py`) — reuse is treated as evidence of
    theft, per RFC 9700 §4.14.2, not as a race to tolerate.

    `rotated_at` is the other half of reuse detection, and is **not**
    the same thing as `revoked_at`: a rotated row is expected, routine
    history (this exact token was legitimately exchanged for the next
    one in the chain) and is not itself evidence of anything wrong — it
    is kept, not deleted, specifically so that if *that* token is ever
    presented again, `tokens.consume_and_rotate` can tell "stale, already
    -superseded token" (→ reuse, revoke the family) apart from "never
    existed" (→ nothing to revoke). `revoked_at` is the family-wide,
    one-way kill switch; `rotated_at` is a per-row, routine "already
    spent" marker that a reuse makes significant only in hindsight.

    `access_token_hash` links this family to the *current* access token
    it most recently minted, purely so logout (which only has the access
    token, via `fastapi_users.current_user`) can find and revoke the
    right family without the frontend having to also send the refresh
    token on logout.
    """

    __tablename__ = "refresh_token"

    token: Mapped[str] = mapped_column(String(length=64), primary_key=True)
    family_id: Mapped[uuid.UUID] = mapped_column(GUID, nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("user.id", ondelete="cascade"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware(timezone=True), nullable=False, default=now_utc
    )
    family_expires_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMPAware(timezone=True), nullable=True
    )
    rotated_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMPAware(timezone=True), nullable=True
    )
    # Indexed: `tokens.revoke_family_by_access_token` (logout) looks
    # this up on every logout call, the same way `family_id` is indexed
    # for the lookup `consume_and_rotate`'s reuse-revoke does.
    access_token_hash: Mapped[str | None] = mapped_column(
        String(length=64), nullable=True, index=True
    )
