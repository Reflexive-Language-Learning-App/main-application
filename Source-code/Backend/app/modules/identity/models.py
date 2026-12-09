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

from fastapi_users.db import (
    SQLAlchemyBaseOAuthAccountTableUUID,
    SQLAlchemyBaseUserTableUUID,
)
from fastapi_users_db_sqlalchemy.access_token import (
    SQLAlchemyBaseAccessTokenTableUUID,
)
from sqlalchemy import Boolean, String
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
