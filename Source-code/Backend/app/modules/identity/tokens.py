"""Refresh-token issuance, rotation, and reuse detection.

Stage 1 §12 (2026-12-10): the access+refresh split `login-and-sessions.md`
§3/§4 named as a deliberate later upgrade (Implementation doc §3/§7) is
built here, on top of the hashed `AccessToken` table from Stage 1
(`auth.py`) and the `RefreshToken` table added alongside it
(`models.py`).

fastapi-users ships exactly one token concept and has no refresh-token
support of its own to extend here — verified directly against its
installed `authentication/` package and `manager.py`: there is nothing
named `refresh` anywhere in either. Everything below is this app's own
code sitting on top of the library, not a library hook with a gap
filled in.

**Rotation + reuse detection, not just expiry** — RFC 9700 §4.14.2 and
RFC 10017 (`OAuth 2.0 for Browser-Based Applications`, Aug 2026) §6.3.2.3
specifically for browser-based clients:

- Every `/refresh` call consumes the presented refresh token (marks it
  `rotated_at`, never deletes it) and issues a new one in the same
  `family_id`.
- Presenting a token that was already rotated away revokes the *entire*
  family immediately — RFC 9700 §4.14.2 treats reuse of a superseded
  token as evidence of theft, not a race to tolerate. The old row is
  kept specifically so this case is distinguishable from "unknown
  token" (which has nothing to revoke).
- `family_expires_at` is fixed at the family's first login and never
  extended on rotation (RFC 9700 §4.14.2's "MUST NOT... extend the
  lifetime of the new refresh token beyond the lifetime of the initial
  refresh token", RFC 10017 §6.3.2.3's worked example) — a live,
  never-detected-as-stolen refresh token still forces a real re-login
  once the family's original window closes.

**Residual risk, flagged rather than hidden (Axiom 4):** this app's
frontend is a "browser-based OAuth client" in RFC 10017 §6.3 terms, not
a BFF or token-mediating backend (§6.1/§6.2) — those patterns keep the
refresh token off the browser entirely, which is the stronger posture
RFC 10017 recommends whenever it's practical. It wasn't picked here
because the problem that forced `auth.py` off cookies in the first
place (WebKit ITP blocking third-party cookies — §12's own rationale)
would block a cross-origin BFF's own session cookie identically; a BFF
only closes this gap if it runs same-origin with the Vercel-hosted
frontend (serverless functions on that same domain, proxying
server-to-server to this Render API), which is new infrastructure, not
a slice of finishing this migration. Flagged as an open item for the
Implementation doc, not built here. Until then: the refresh token is
reachable by injected JS the same way the access token is (RFC 10017
§5.1.1/§5.1.2); rotation + reuse detection + the family cap below are
what limit the blast radius of a *single* theft, and are explicitly
*not* effective against the "persistent theft" variant (§5.1.2) where
the attacker keeps stealing every rotated token as it's issued — the
real defenses for that are the ones already in `app/main.py`/output
encoding generally (keeping malicious JS out in the first place), not
anything a token-table design can fix.
"""

import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

# `hash_token` lives in `auth.py`; this module depends on that one,
# never the reverse — `ACCESS_TOKEN_LIFETIME_SECONDS` (what
# `DatabaseStrategy.lifetime_seconds`, also in `auth.py`, enforces)
# used to live in *this* file and get imported the other way, which
# was a circular import. Keeping the dependency one-directional is why
# that constant moved to `auth.py` instead.
from app.modules.identity.auth import hash_token
from app.modules.identity.models import AccessToken, RefreshToken

# RFC 10017 §6.3.2.3's own worked example uses a family several times
# the access-token lifetime; 14 days is this app's V1 call (tune against
# real usage, same caveat `_MIN_ZXCVBN_SCORE` already carries) — long
# enough that a returning learner doesn't re-login constantly, short
# enough that a *never-detected* stolen refresh token still expires on
# a human timescale rather than indefinitely.
REFRESH_TOKEN_FAMILY_LIFETIME_SECONDS = 60 * 60 * 24 * 14


def _raw_token() -> str:
    """Same construction as `DatabaseStrategy._create_access_token_dict`
    (verified directly: `secrets.token_urlsafe()`, no args — 32 random
    bytes, base64url-encoded) — nothing fancier is needed for an opaque
    bearer value; `auth.py`'s `hash_token` is what protects it at rest.
    """
    return secrets.token_urlsafe()


class RefreshTokenInvalid(Exception):
    """Unknown, revoked, or expired refresh token — nothing to redeem."""


class RefreshTokenReused(RefreshTokenInvalid):
    """The presented token was once valid but already rotated away.

    Raised *after* the whole family has already been revoked inside
    `consume_and_rotate` — by the time the caller sees this, the damage
    containment already happened; this exception is only the signal to
    answer with the same 401 `RefreshTokenInvalid` gets (routes.py),
    per `login-and-sessions.md` §5's generic-error precedent: a reuse
    revoke that *also* told the caller "that used to be valid" would be
    a (small) oracle for which tokens were ever real.
    """


@dataclass(frozen=True)
class RotationResult:
    user_id: uuid.UUID
    family_id: uuid.UUID
    family_expires_at: datetime


async def issue_refresh_family(
    session: AsyncSession, user_id: uuid.UUID, access_token_raw: str, *, prefix: str = ""
) -> str:
    """First refresh token of a new login — starts a new `family_id`.

    `access_token_raw` is linked via its hash purely so `revoke_family_
    by_access_token` (logout) can find this family from the one thing
    `fastapi_users.current_user_token` hands a route — the access
    token — without the frontend also having to send the refresh token
    on logout.
    """
    raw = prefix + _raw_token()
    now = datetime.now(timezone.utc)
    row = RefreshToken(
        token=hash_token(raw),
        family_id=uuid.uuid4(),
        user_id=user_id,
        created_at=now,
        family_expires_at=now
        + timedelta(seconds=REFRESH_TOKEN_FAMILY_LIFETIME_SECONDS),
        access_token_hash=hash_token(access_token_raw),
    )
    session.add(row)
    await session.commit()
    return raw


async def consume_and_rotate(session: AsyncSession, raw_refresh_token: str) -> RotationResult:
    """Redeem `raw_refresh_token` exactly once. Caller mints the next
    access token, then calls `issue_rotation` with this result to mint
    the next refresh token in the same family — split in two calls
    because the new access token (needed to link the next refresh row,
    same as `issue_refresh_family`) doesn't exist until after this
    function has already validated the presented one.

    Raises `RefreshTokenReused` (a `RefreshTokenInvalid`) and revokes
    the whole family if the token was valid once but already consumed.
    Raises plain `RefreshTokenInvalid` if it's unknown, explicitly
    revoked, or past `family_expires_at` — none of those can be mapped
    back to a family to revoke further (unknown has none; the other two
    already are revoked/dead).
    """
    hashed = hash_token(raw_refresh_token)
    result = await session.execute(select(RefreshToken).where(RefreshToken.token == hashed))
    row = result.scalar_one_or_none()

    if row is None:
        raise RefreshTokenInvalid("refresh_token_not_found")

    now = datetime.now(timezone.utc)

    if row.revoked_at is not None:
        raise RefreshTokenInvalid("refresh_token_revoked")

    if row.family_expires_at <= now:
        raise RefreshTokenInvalid("refresh_token_family_expired")

    if row.rotated_at is not None:
        # This exact row was already exchanged for the next one in its
        # family at some point in the past. A *correct* client never
        # presents it again — it would have the next token instead —
        # so this is reuse: someone else has a copy. Kill the whole
        # chain now, not just this row (RFC 9700 §4.14.2).
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == row.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await session.commit()
        raise RefreshTokenReused("refresh_token_reused")

    row.rotated_at = now
    await session.commit()

    return RotationResult(
        user_id=row.user_id,
        family_id=row.family_id,
        family_expires_at=row.family_expires_at,
    )


async def issue_rotation(
    session: AsyncSession,
    rotation: RotationResult,
    access_token_raw: str,
    *,
    prefix: str = "",
) -> str:
    """The next link in `rotation.family_id`'s chain — see
    `consume_and_rotate`'s docstring for why this is a second call.
    `family_expires_at` is copied forward unchanged, never extended
    (RFC 9700 §4.14.2's third MUST, restated in `models.py`).
    """
    raw = prefix + _raw_token()
    row = RefreshToken(
        token=hash_token(raw),
        family_id=rotation.family_id,
        user_id=rotation.user_id,
        created_at=datetime.now(timezone.utc),
        family_expires_at=rotation.family_expires_at,
        access_token_hash=hash_token(access_token_raw),
    )
    session.add(row)
    await session.commit()
    return raw


async def revoke_family_by_access_token(session: AsyncSession, access_token_raw: str) -> None:
    """Logout: revoke whatever refresh family this access token's
    session minted, found via `access_token_hash` (see
    `issue_refresh_family`'s docstring). A no-op, not an error, if none
    is found — e.g. a session from before this stage shipped, or an
    access token a caller is logging out with a second time.
    """
    hashed = hash_token(access_token_raw)
    result = await session.execute(
        select(RefreshToken.family_id).where(RefreshToken.access_token_hash == hashed)
    )
    family_id = result.scalar_one_or_none()
    if family_id is None:
        return

    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await session.commit()


async def revoke_all_sessions_for_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Stage 5 (doc §7 "Sessions after password reset/change" row): end
    every session the user has, in every transport.

    Bearer, cookie and "both" sessions all live in the one `AccessToken`
    table (§13), so one delete covers all three; refresh families are
    revoked (`revoked_at`), not deleted, for the same reason
    `consume_and_rotate` keeps rotated rows — a later replay of one of
    them stays distinguishable from an unknown token.
    """
    now = datetime.now(timezone.utc)
    await session.execute(delete(AccessToken).where(AccessToken.user_id == user_id))
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await session.commit()
