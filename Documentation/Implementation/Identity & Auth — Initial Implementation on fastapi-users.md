# Identity & Auth — Initial Implementation on fastapi-users

Dec 8, 2026 · rajkumar-work

Milestone **Login & Account Handling (Email)** is due Dec 10, 2026. This doc proposes building it on **fastapi-users** as a deliberately interim implementation — the custom, server-side-revocable-session design already specified across `Documentation/Proposal/login/` stays the long-term target; fastapi-users gets a working, correct version shipped inside the window, upgradeable slice by slice later rather than built from zero now.

## 1. Scope and Decision

**Decision: build on `fastapi-users` now; keep `Documentation/Proposal/login/` as the target architecture to migrate toward.** The six docs in that folder (session model, OAuth schema, registration, email verification, password reset, guest conversion) describe real decisions, each grounded in a cloned reference codebase — they are not being discarded. They describe a *destination*. `fastapi-users` is the vehicle that gets a working register → login → logout → password-reset round trip shipped against the real Neon database inside the two-day window, with each later proposal slice layered on top rather than hand-built from zero now.

This works because the two aren't as far apart as they first look: `oauth-providers.md` §3 already specifies the `users` + `oauth_accounts` split as `fastapi-users` ships it (`SQLAlchemyBaseUserTableUUID` / `SQLAlchemyBaseOAuthAccountTableUUID`), and the target repo's backend already uses plain async SQLAlchemy + asyncpg — `fastapi-users`' expected ORM, not the reference template's SQLModel. The gap is mostly in the session/token layer (§3 below) and in things no library gives you for free (§8).

### Why Neon Auth was dropped — confirmed

`pre_implementation_decisions.md` §4 flagged this as unresolved; it's now resolved by checking Neon's own docs directly. Neon's roadmap page states plainly that a standalone frontend and backend on different domains — exactly this project's Vercel-frontend/Render-backend split — is not yet supported, listed as "coming soon," because Managed Better Auth's sessions are HTTP-only cookies that can't be securely shared across domains in that topology. The example it gives of an unsupported shape (a separate frontend talking to an independent backend) is this project's architecture, not an edge case of it.

This doesn't just rule out Neon Auth; it's a second, independent confirmation that §4's underlying problem — a cross-origin cookie session between two independently-hosted services — is real and has to be solved explicitly, by us, whichever library issues the cookie. §3 below is that solution.

**Sources:** [Neon Auth roadmap](https://neon.com/docs/auth/roadmap) · [About Managed Better Auth](https://neon.com/docs/auth/about) · as of 2026-12-07

## 2. Schema

Verified directly against `fastapi-users`' own `examples/sqlalchemy-oauth/app/db.py` (cloned and read, not from memory): its base classes produce exactly the split `oauth-providers.md` §3 already decided on, as a plain SQLAlchemy 2.0 Declarative model — no SQLModel involved.

```python
# app/modules/identity/models.py
from fastapi_users.db import (
    SQLAlchemyBaseOAuthAccountTableUUID,
    SQLAlchemyBaseUserTableUUID,
)
from sqlalchemy.orm import Mapped, relationship
from app.core.db import Base  # existing Declarative base

class OAuthAccount(SQLAlchemyBaseOAuthAccountTableUUID, Base):
    pass

class User(SQLAlchemyBaseUserTableUUID, Base):
    is_guest: Mapped[bool] = ... # default False — guest-account-migration.md §3, added now
    oauth_accounts: Mapped[list[OAuthAccount]] = relationship("OAuthAccount", lazy="joined")
```

`SQLAlchemyBaseUserTableUUID` already provides `id` (UUID), `email`, `hashed_password` (nullable-capable), `is_active`, `is_superuser`, `is_verified`. `is_verified` is `fastapi-users`' own flag and is exactly `email-verification.md`'s `email_verified_at` concept, just boolean instead of a timestamp — one real, acceptable simplification rather than a divergence worth fighting: add `email_verified_at: Mapped[datetime | None]` alongside it only if the timestamp itself (not just the boolean) is needed downstream (e.g. for a "verify again after N days" policy); nothing in the milestone scope currently needs it.

`oauth_accounts`'s `unique (provider, provider_account_id)` constraint from `oauth-providers.md` §3 is built into `SQLAlchemyBaseOAuthAccountTableUUID` already. `is_guest` is the one column this schema adds beyond what `fastapi-users` ships — everything else in §3's target shape is already there.

## 3. Session & Auth Backend

`login-and-sessions.md` §3 rejects a stateless JWT specifically because it can't be revoked, and requires an opaque, DB-backed token. Verified directly in `fastapi_users/authentication/strategy/db/strategy.py`: `DatabaseStrategy` is exactly that — `secrets.token_urlsafe()` generates the token, a row goes into an access-token table, and `destroy_token()` does a real `DELETE` on logout. This is not an approximation of the proposal's session model; it is the same design, shipped.

Paired with `CookieTransport` (also read directly, `fastapi_users/authentication/transport/cookie.py`), which sets `HttpOnly`, `Secure`, and — critically — accepts `cookie_samesite="none"` natively. That is the exact setting `pre_implementation_decisions.md` §4 and `login-and-sessions.md` §7 require for the Vercel/Render cross-origin split, with no custom cookie code needed.

```python
# app/modules/identity/auth.py
from fastapi_users.authentication import AuthenticationBackend, CookieTransport
from fastapi_users.authentication.strategy.db import DatabaseStrategy

cookie_transport = CookieTransport(
    cookie_name="reflexive_session",
    cookie_max_age=60 * 60 * 24 * 30,   # revocation, not expiry, is the real control — §3
    cookie_secure=True,
    cookie_samesite="none",             # pre_implementation_decisions.md §4
)

def get_database_strategy(access_token_db=Depends(get_access_token_db)) -> DatabaseStrategy:
    return DatabaseStrategy(access_token_db, lifetime_seconds=None)  # lifetime via revocation, not TTL

auth_backend = AuthenticationBackend(
    name="cookie",
    transport=cookie_transport,
    get_strategy=get_database_strategy,
)
```

**Real simplification, stated plainly, not hidden:** this is a *single* opaque session token, validated by DB read on every request — not the proposal's separate short-lived access token (in-memory, 15 min) plus long-lived refresh token (cookie). `login-and-sessions.md` §4's in-memory-access-token design exists specifically to avoid a DB read on every request; `DatabaseStrategy` does a DB read on every request by construction. For V1 traffic this is very likely fine — the proposal's own §3 already accepts "a DB read on every `/refresh`" as a non-issue at this scale, and this is one DB read per request instead, which is the same order of cost, not a new category of one. The access/refresh split is a real, deliberate upgrade to layer in later (§7 has the concrete path), not something lost.

**Token storage gap, worth a deliberate call:** `DatabaseStrategy._create_access_token_dict` stores the raw token in the access-token table, not a hash of it — `login-and-sessions.md` §3 specifies `refresh_token_hash`, never the raw value, per password-storage discipline. A DB-dump or backup leak exposes live sessions directly under the default. This is fixable (subclass the access-token table/model to hash on write and look up by hash on read) but isn't default behavior — flagged here as a hardening item, not silently accepted (§9).

## 4. Password Hashing & Strength

`login-and-sessions.md` §11 lists "pin the password hashing scheme (Argon2id recommended)" as an open item. `fastapi-users` resolves it: its default `PasswordHelper` uses `pwdlib` with Argon2id as the primary hasher (bcrypt as a fallback/verify-and-upgrade path for any legacy hash) — this is the same hashing stack the reference template uses (confirmed directly in its `core/security.py`), so this isn't a `fastapi-users`-specific choice, it's the current community-standard default for this framework. No action needed beyond accepting the default.

`registration.md` §4's score-based `zxcvbn` policy is not something `fastapi-users` ships — its built-in validator is a `PasswordValidator` protocol which defaults to only a length check. The hook point is real and clean: override `UserManager.validate_password()` to run `zxcvbn-python` and raise `InvalidPasswordException("password_too_weak")` below the chosen score threshold, which the library already surfaces as a structured 400 error. One open item carried over unchanged from `registration.md` §8: confirm `zxcvbn-python` as a new dependency in `tech_stack.md`.

## 5. Wire Contract

The proposal's `/api/identity/*` paths are the ones the Vue frontend should keep targeting — `fastapi_users.get_*_router()` calls are mounted under that prefix rather than `fastapi-users`' own example prefixes, so nothing in `login-and-sessions.md` §10's frontend shape needs to change for this to work.

| Proposal endpoint | `fastapi-users` router | Notes |
| --- | --- | --- |
| `POST /api/identity/register` | `get_register_router()` | Matches `registration.md` §7 once `validate_password` is overridden (§4) |
| `POST /api/identity/login` | `get_auth_router(auth_backend)` | Returns 400 on bad credentials by default — generic-message behavior (§7 below) needs a thin override |
| `POST /api/identity/logout` | `get_auth_router(auth_backend)` | Calls `DatabaseStrategy.destroy_token` — real revoke, matches §9 |
| `POST /api/identity/logout-all` | *(none built in)* | Custom route: `DELETE FROM access_tokens WHERE user_id = :id` |
| `POST /api/identity/password-reset/request` | `get_reset_password_router()` (`/forgot-password`) | Mechanism differs — §7 |
| `POST /api/identity/password-reset/confirm` | `get_reset_password_router()` (`/reset-password`) | Mechanism differs — §7 |
| `POST /api/identity/verify-email/send` | `get_verify_router()` (`/request-verify-token`) | Mechanism differs — §7 |
| `POST /api/identity/verify-email/confirm` | `get_verify_router()` (`/verify`) | Mechanism differs — §7 |
| `GET /api/identity/oauth/github/authorize` + `/callback` | `get_oauth_router(github_client, auth_backend, SECRET)` | Verified-email check is **not** built in — §6 |
| `POST /api/identity/guest-session` | *(none built in)* | Custom route — §8 |
| `POST /api/identity/convert/password`, `/convert/github/*` | *(none built in)* | Custom routes — §8 |

Path aliasing (`register` instead of `fastapi-users`' default route names) is a one-line `prefix`/route-rename concern, not an architectural one — omitted here for brevity, not because it's unresolved.

## 6. GitHub OAuth

Note first: the Dec 10 milestone's stated scope is email/password only — OAuth is explicitly out of scope for *this* milestone per the milestone description, and `oauth-providers.md` §9 already defers Google/Apple. GitHub itself is in the broader proposal, not this deadline. Included here because the schema (§2) already assumes it and it's cheap to wire once email/password auth exists — sequencing call is §10.

`fastapi_users.get_oauth_router()` (confirmed via `examples/sqlalchemy-oauth/app/app.py`) handles the OAuth2 dance — redirect, callback, `state` validation — using `httpx-oauth`'s `GitHubOAuth2` client, and performs account linking by email automatically (`associate_by_email`), matching `oauth-providers.md` §6 exactly.

**Gap that must be closed before shipping GitHub login, not after:** `oauth-providers.md` §5 treats the verified-primary-email check as non-negotiable, citing GHSA-7j95-vh8g-f365 — an attacker-controlled unverified "primary" email on GitHub must never be trusted as an account-linking key. `fastapi-users`' default OAuth flow takes whatever email the provider's user-info response returns and does not independently call `/user/emails` to check `verified: true`. This has to be added as an override on the OAuth callback (or by subclassing the router/manager to re-fetch `/user/emails` and reject with `oauth_provider_unverified_email` per the proposal's own wire contract, §8, if no verified-primary entry exists) — using the library does not make this check optional; it just isn't where `fastapi-users` happens to put it by default.

## 7. Known Deviations From the Long-Term Proposal

Verified directly in `fastapi_users/manager.py`: `forgot_password()`/`reset_password()` issue and check a **stateless, signed JWT** containing the user ID and a hash of the current password (so the token self-invalidates when the password actually changes). This is the exact Django-style `PasswordResetTokenGenerator` approach `password-reset.md` §4 explicitly considered and rejected in favor of a DB-backed `password_reset_tokens` table, specifically for auditable single-use and bulk-invalidation. The same stateless-JWT pattern is used for email verification.

| Area | Proposal decision | `fastapi-users` default | V1 call |
| --- | --- | --- | --- |
| Password reset / email verify tokens | DB-backed table, explicit `used_at` (`password-reset.md` §4) | Stateless signed JWT, self-invalidating on password change | **Accept default for V1.** Functionally safe (still single-use in effect, since the password-hash fingerprint changes on use); the audit/bulk-revoke property is the only real loss, and no V1 requirement needs it. Revisit if an incident response need ever surfaces. |
| Login error messages | Identical generic message for unknown-email vs wrong-password (`login-and-sessions.md` §5) | Returns `400` either way already — no enumeration leak by default | **No change needed** — this one already matches. |
| Password reset enumeration | Response identical regardless of account existence (`password-reset.md` §3) | `get_reset_password_router()`'s `/forgot-password` already returns `202` unconditionally | **No change needed** — this one already matches too. |
| Reset-on-OAuth-only-account | Explicit open decision, (a) vs (b) (`password-reset.md` §6) | `forgot_password()` raises if `hashed_password` is unset (no password to reset) | **Still an open product decision** — needs the same explicit (a)/(b) call the proposal flagged; the library doesn't resolve it either way, it just fails closed. |

The JWT-token row is the one real architectural divergence in this section; the other three are the library already agreeing with the proposal's own threat-modeling, confirmed rather than assumed.

## 8. What No Library Gives You Here

`login-and-sessions.md` §6 already notes rate limiting is out of scope for `fastapi-users` (and Directus) as a reference — confirmed, there's nothing in `fastapi_users/` that touches it. These are genuinely custom, regardless of library choice, so the library decision doesn't move these items — listed so they aren't mistaken for solved:

- **Rate limiting** (`login-and-sessions.md` §6) — per-IP limit on `/login` and the OAuth callback. Needs `slowapi` or equivalent middleware; the proposal's own open item about a Postgres-backed counter vs. adding Redis (`email-verification.md` §7) is still unresolved and applies equally here.
- **CSRF origin-allowlist** (`login-and-sessions.md` §7) — custom middleware checking `Origin` against the frontend's deployed origin(s) for unsafe methods. Becomes load-bearing the moment `SameSite=None` ships (§3 above), which it does here.
- **Guest mode** (`guest-account-migration.md`) — `is_guest` column exists (§2), but the `POST /guest-session` route, the `convert/*` routes, and the §5 email-collision handling are all new code against `fastapi-users`' `BaseUserManager` methods (`create()`, a custom `convert_guest()` helper), not anything the library provides.
- **`logout-all`** — one extra route (§5 table), trivial once the access-token table exists.

None of this is a reason to avoid `fastapi-users` — a hand-rolled implementation would need to write all four from scratch too, on top of everything else. It's listed to keep the milestone's real remaining surface area visible rather than implicitly counted as "done" once the library is wired in.

## 9. Open Decisions

Carried over from the proposal docs, still unresolved by choosing `fastapi-users` (the library doesn't answer product questions):

1. **Hard vs. soft email-verification gate** (`email-verification.md` §5) — recommendation on file (soft gate, scoped to ranked leaderboard) but not locked.
2. **OAuth-only account + password reset, (a) vs (b)** (`password-reset.md` §6, §7 table above).
3. **Guest/existing-account email collision** (`guest-account-migration.md` §5) — stated there as the single hardest open question in the whole folder; nothing here resolves it.
4. **Rate-limit store: Postgres counter table vs. adding Redis** (`email-verification.md` §7) — now also gates §8's rate limiting, not just verification codes.

New, specific to this implementation:

5. **Access-token hashing** (§3) — accept raw-token storage for V1, or add a thin subclass that hashes before write now? Low effort either way; worth a yes/no before the first migration, not after.
6. **Confirm `zxcvbn-python` and any new dependency this introduces** (§4) is acceptable against `tech_stack.md`, same as `registration.md` §8 already flagged.

## 10. Build Ladder & Falsifiable Question

Per `AGENTS.md`, the question this build has to answer, not just produce a plausible artifact against:

> **Does a real register → login → "get current user" → logout round trip work end-to-end against this repo's actual Neon/asyncpg Postgres, with the session cookie surviving a real Vercel→Render cross-origin request — not just "the server starts and `/docs` renders"?**

If this folder is promoted into `Documentation/Implementation/` (per that folder's own entry rule — `git mv`, then break into stages), the ladder:

| Stage | Scope | Status |
| --- | --- | --- |
| 1 | `users`/`oauth_accounts` models + Alembic migration; `fastapi-users` wired with `CookieTransport` + `DatabaseStrategy`; register/login/logout round-trips locally against real Neon Postgres | next |
| 2 | Cross-origin cookie proven against the actual deployed Vercel/Render split (`SameSite=None`, CSRF origin-allowlist from §8) — this is the falsifiable question above, checked for real, not assumed from local `curl` | queued |
| 3 | `zxcvbn` password-strength override (§4); rate limiting on `/login` (§8) | queued |
| 4 | Email verification — soft gate on ranked leaderboard per open item #1 (§9), once decided | queued |
| 5 | Password reset, accepting the stateless-JWT default (§7); OAuth-only-account behavior per open item #2, once decided | queued |
| 6 | Guest mode: `is_guest` flows, conversion routes, collision handling per open item #3 — explicitly **not** gated by the Dec 10 milestone, since the milestone's own scope excludes it | queued |
| 7 | GitHub OAuth (§6), including the verified-email override — explicitly out of the Dec 10 milestone's stated scope; sequenced after email/password is solid | queued |

Stages 1–3 cover the milestone's literal scope (signup, login/logout, hashing, error handling) within the window; 4–5 cover the milestone's remaining items (verify-email, password reset, account lifecycle) and should still fit before Dec 10 given how much §4/§7 resolve for free. 6–7 are explicitly post-milestone per the milestone's own stated exclusions, not cut corners.

Per Axiom 6, Stage 1 doesn't start until this doc's open decisions (§9) that gate it — specifically #5 (token hashing) — are answered; the rest can be decided in parallel with Stage 1's work since they gate later stages, not this one.
