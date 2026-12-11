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
from app.core.db import Base  # created in Stage 1 — not present on this branch yet

class OAuthAccount(SQLAlchemyBaseOAuthAccountTableUUID, Base):
    pass

class User(SQLAlchemyBaseUserTableUUID, Base):
    is_guest: Mapped[bool] = ... # default False — guest-account-migration.md §3, added now
    oauth_accounts: Mapped[list[OAuthAccount]] = relationship("OAuthAccount", lazy="joined")
```

`SQLAlchemyBaseUserTableUUID` already provides `id` (UUID), `email`, `hashed_password` (nullable-capable), `is_active`, `is_superuser`, `is_verified`. `is_verified` is `fastapi-users`' own flag and is exactly `email-verification.md`'s `email_verified_at` concept, just boolean instead of a timestamp — one real, acceptable simplification rather than a divergence worth fighting: add `email_verified_at: Mapped[datetime | None]` alongside it only if the timestamp itself (not just the boolean) is needed downstream (e.g. for a "verify again after N days" policy); nothing in the milestone scope currently needs it.

**Baseline note (Axiom 6):** `app/core/` currently holds only `config.py`; `sqlalchemy[asyncio]`, `alembic` and `asyncpg` are declared dependencies, but there is no engine, session factory or `Base` yet. Stage 1 creates `app/core/db.py` (async engine, session dependency, `Base`) and the first Alembic migration — that setup is new work, not something to import.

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

**Token storage gap, worth a deliberate call:** `DatabaseStrategy._create_access_token_dict` stores the raw token in the access-token table, not a hash of it — `login-and-sessions.md` §3 specifies `refresh_token_hash`, never the raw value, per password-storage discipline. A DB-dump or backup leak exposes live sessions directly under the default. This is fixable (subclass the access-token table/model to hash on write and look up by hash on read) but isn't default behavior. **Decision: hash now, in Stage 1** (§9 #5) — doing it before the first migration avoids a later token-table change that would log everyone out.

## 4. Password Hashing & Strength

`login-and-sessions.md` §11 lists "pin the password hashing scheme (Argon2id recommended)" as an open item. `fastapi-users` resolves it: its default `PasswordHelper` uses `pwdlib` with Argon2id as the primary hasher (bcrypt as a fallback/verify-and-upgrade path for any legacy hash) — this is the same hashing stack the reference template uses (confirmed directly in its `core/security.py`), so this isn't a `fastapi-users`-specific choice, it's the current community-standard default for this framework. No action needed beyond accepting the default.

`registration.md` §4's score-based `zxcvbn` policy is not something `fastapi-users` ships — its built-in validator is a `PasswordValidator` protocol which defaults to only a length check. The hook point is real and clean: override `UserManager.validate_password(password, user)` to run `zxcvbn` and raise `InvalidPasswordException("password_too_weak")` below the chosen score threshold, which the library already surfaces as a structured 400 error. **Decision: use the `zxcvbn` package** (PyPI `zxcvbn` 4.5.0, pure Python, ~400 KB — not `zxcvbn-python`, which is an older 4.4.24 release). Pass the user's email as `user_inputs` so passwords built from it are penalized, cap passwords at 128 characters, and start with a modest score threshold (tune against real sign-ups). It runs only on register, reset and password change. Remaining housekeeping carried over from `registration.md` §8: list `zxcvbn` in `tech_stack.md`.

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
| `GET`/`PATCH /api/identity/users/me` | `get_users_router()` | Update own profile/email. Verified in `manager._update`: changing the email resets `is_verified` to false automatically. The router's `DELETE /{id}` is superuser-only — there is no self-delete |
| `DELETE /api/identity/users/me` (deactivate) | *(none built in)* | Custom route: set `is_active=false` and delete the caller's access tokens — §8, open decision #7 |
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
| Login error messages | Identical generic message for unknown-email vs wrong-password (`login-and-sessions.md` §5) | Returns `400` either way already — no enumeration leak by default; `manager.authenticate` also hashes the supplied password when the email is unknown, so timing doesn't leak either (verified) | **No change needed** — this one already matches. |
| Password reset enumeration | Response identical regardless of account existence (`password-reset.md` §3) | `get_reset_password_router()`'s `/forgot-password` already returns `202` unconditionally | **No change needed** — this one already matches too. |
| Sessions after password reset/change | Revoke other sessions on reset (`password-reset.md`) | Not done — the library never touches the access-token table | **Add a small `UserManager` hook** (`on_after_reset_password`, and `on_after_update` when `password` is in the update dict) that deletes the user's access tokens. One query; cheap now, awkward to retrofit after sessions exist in the wild. **Built in Stage 5** (`tokens.revoke_all_sessions_for_user`): deletes every access token (bearer, cookie and `both` alike, §13) and revokes every refresh family. |
| Reset-on-OAuth-only-account | Explicit open decision, (a) vs (b) (`password-reset.md` §6) | `forgot_password()` raises if `hashed_password` is unset (no password to reset) | **Still an open product decision** — needs the same explicit (a)/(b) call the proposal flagged; the library doesn't resolve it either way, it just fails closed. |
| Email-verification wire contract (`email-verification.md` §6) — built in Stage 4, verified directly against the shipped routes, not just the mechanism row above | `send`: `200 {message: "check your email"}`, authenticated, no body. `confirm`: `body: {code: string}`; `400 {error: "invalid_code"}` \| `{error: "expired_code"}` | `send`: `202`, no body, **unauthenticated**, `email` required in the request body (matches the library's real `request_verify()` call shape, and — same as `forgot-password` — always 202s to avoid leaking which emails are registered, a stance the proposal itself already takes for confirm). `confirm`: `body: {token: string}` (a JWT, not a short code — follows from the mechanism row above); success returns the full `UserRead` object, not an implicit bare `200`; errors are `400 {detail: "VERIFY_USER_BAD_TOKEN"}` (no invalid-vs-expired distinction — a single stateless JWT check can't tell those apart the way a stored, TTL'd code can) and a case the proposal didn't anticipate at all, `400 {detail: "VERIFY_USER_ALREADY_VERIFIED"}` | **Accepted as part of adopting the library's stateless-JWT mechanism** (same row above) — these are the concrete wire-level consequences of that choice, not independent decisions. Flagged here, specifically, because `identity/routes.py`'s own code comments derive this shape "by analogy" to the password-reset row rather than this doc stating it outright; a frontend implementer reading only the wire contract in `email-verification.md` §6 would get the status codes, field names and error-body shape wrong without this row. |

The JWT-token row is the one real architectural divergence in this section; the login/password-reset enumeration rows are the library already agreeing with the proposal's own threat-modeling, confirmed rather than assumed; the email-verification row is that same JWT choice's wire-level fallout, made explicit.

**Known, not yet resolved, independent of the above:** `registration.md` §7's wire contract states that a successful registration "issues a session identical to a successful login." Verified directly in `fastapi_users/router/register.py`: the register route only creates the user and returns `201` with the `UserRead` body — no cookie is set, no session is issued. Stage 1's own test (`test_identity_stage1.py`) confirms this in practice: it performs a separate, explicit `POST /login` after registering, which would be redundant if registration already logged the caller in. The §5 table's note for `POST /api/identity/register` ("Matches `registration.md` §7 once `validate_password` is overridden") is therefore incomplete as written — the password-validation part matches, the auto-login part does not. This is a Stage 1 behavior, not something Stage 4 introduced or fixed; left here as a flagged, unresolved gap rather than corrected, since auto-login-on-register is a product/UX call (two requests vs. one from the frontend) that hasn't been made either way.

**Also flagged, project-wide, not resolved here:** every proposal doc in `Documentation/Proposal/login/` (`registration.md`, `login-and-sessions.md`, `password-reset.md`, `oauth-providers.md`, `guest-account-migration.md`) specifies error responses as `{error: "snake_case_code"}`. Every endpoint actually shipped so far (register, login, and now email verification, per the row above) returns `fastapi-users`' own `{detail: "SCREAMING_SNAKE_CODE"}` shape instead (occasionally nested, e.g. password validation's `{detail: {code, reason}}`). This has been true since Stage 1 and is not specific to email verification — it just wasn't written down anywhere in this doc's "Known Deviations" section until now. Worth a deliberate decision (adopt `detail` project-wide in the proposal docs, or add a response-shaping layer to match the proposal) before the frontend is built against either shape in earnest.

## 8. What No Library Gives You Here

`login-and-sessions.md` §6 already notes rate limiting is out of scope for `fastapi-users` (and Directus) as a reference — confirmed, there's nothing in `fastapi_users/` that touches it. These are genuinely custom, regardless of library choice, so the library decision doesn't move these items — listed so they aren't mistaken for solved:

- **Rate limiting** (`login-and-sessions.md` §6) — per-IP limit on `/login` and the OAuth callback. Needs `slowapi` or equivalent middleware; the proposal's own open item about a Postgres-backed counter vs. adding Redis (`email-verification.md` §7) is still unresolved and applies equally here. **Also applies, and is live now, not just planned:** `verify-email/send` and `verify-email/confirm` (Stage 4) are both unauthenticated routes shipped with zero rate limiting — `email-verification.md` §6 bakes an issuance cap and a verify-attempt cap directly into its wire contract for exactly this reason (unlimited `send` calls enable an email-spam vector once real delivery is wired per open item #8; unlimited `confirm` attempts enable brute-forcing a token within its lifetime). Deferred to Stage 7 along with `/login`, same as the rest of this bullet, but worth naming explicitly here since these two routes are the ones actually running unguarded today.
- **CSRF origin-allowlist** (`login-and-sessions.md` §7) — custom middleware checking `Origin` against the frontend's deployed origin(s) for unsafe methods. Becomes load-bearing the moment `SameSite=None` ships (§3 above), which it does here.
- **Guest mode** (`guest-account-migration.md`) — `is_guest` column exists (§2), but the `POST /guest-session` route, the `convert/*` routes, and the §5 email-collision handling are all new code against `fastapi-users`' `BaseUserManager` methods (`create()`, a custom `convert_guest()` helper), not anything the library provides.
- **`logout-all`** — one extra route (§5 table), trivial once the access-token table exists.
- **Deactivate own account** — one extra route (§5 table): `is_active=false` plus token deletion. Hard delete is deliberately not built (open decision #7).

None of this is a reason to avoid `fastapi-users` — a hand-rolled implementation would need to write all four from scratch too, on top of everything else. It's listed to keep the milestone's real remaining surface area visible rather than implicitly counted as "done" once the library is wired in.

## 9. Open Decisions

Carried over from the proposal docs, still unresolved by choosing `fastapi-users` (the library doesn't answer product questions):

1. **Hard vs. soft email-verification gate** (`email-verification.md` §5) — **Decided 2026-12-10: soft gate.** The milestone's "error handling for unverified email" is met by `current_verified_user` (`identity/routes.py`), a structured `403 {"error": "email_not_verified"}` — built as a thin wrapper around the library's own `current_user(active=True)`, because `current_user(active=True, verified=True)` as described in this doc's earlier draft raises a *bare* `403` with no body (verified directly in `fastapi_users/authentication/authenticator.py`), not the structured one this item promises. **Still open:** which actions besides ranked-leaderboard submission get gated (`email-verification.md` §7 item 2) — no gated route exists yet to decide this against (`reflex_arena/routes.py` is still a stub), so `current_verified_user` is exported, unattached, for whichever route takes it up first.
2. **OAuth-only account + password reset, (a) vs (b)** (`password-reset.md` §6, §7 table above) — **Deferred with OAuth.** OAuth is not part of the initial implementation, so no OAuth-only accounts exist; decide when OAuth is picked up.
3. **Guest/existing-account email collision** (`guest-account-migration.md` §5) — **Deferred.** Guest mode is not part of the initial implementation; decide when it is picked up.
4. **Rate-limit store** (`email-verification.md` §7) — **Decided: Postgres counter table for now; add Redis before production deployment if load or latency warrants it.** Rate limiting itself is post-milestone (Stage 7).

New, specific to this implementation:

5. **Access-token hashing** (§3) — **Decided: hash now.** Store `sha256(token)` in the access-token table and look up by hash on read; the raw token only ever exists in the cookie. SHA-256 is enough (not Argon2) because the token is 256 bits of `secrets.token_urlsafe()` randomness, so there is nothing to brute-force and a slow hash would only add cost to every request.
6. **Password-strength dependency** (§4) — **Decided: use `zxcvbn`.** Add it to `tech_stack.md` when Stage 3 lands.
7. **Deactivate vs. hard delete** — **Decided: deactivate by default.** Hard delete is an explicit, opt-in action, planned for a settings → privacy screen later; it is not built in the initial implementation and needs a cascade/retention policy for user-owned data first.
8. **Email delivery provider** — **Partially resolved 2026-12-10.** Console-log stand-in adopted and built for Stage 4 (`UserManager.on_after_request_verify`/`on_after_verify`, `identity/manager.py` — standard `logging`, not `print()`, so it's `caplog`-testable): logs `to=<email> token=<token>` instead of sending real email. A real provider (SMTP, Resend or similar) is still **open** and must be decided before this ships to anyone outside the dev console — Stage 5 (password reset) reuses the same stand-in rather than re-deciding this — built 2026-12-11 (`on_after_forgot_password`, same logger and `to=… token=…` format).

## 10. Build Ladder & Falsifiable Question

Per `AGENTS.md`, the question this build has to answer, not just produce a plausible artifact against:

> **Does a real register → login → "get current user" → logout round trip work end-to-end against this repo's actual Neon/asyncpg Postgres, with the session cookie surviving a real Vercel→Render cross-origin request — not just "the server starts and `/docs` renders"?**

This doc now lives in `Documentation/Implementation/`; the table below is its stage ladder (one stage `current` at a time, each finished and tested before the next — Axiom 4).

| Stage | Scope | Status |
| --- | --- | --- |
| 1 | `app/core/db.py` + `users`/`oauth_accounts` models + Alembic migration; `fastapi-users` wired with `CookieTransport` + `DatabaseStrategy` over a hashed-token access-token table (§9 #5); register/login/logout round-trips locally against real Neon Postgres | **done** — verified 2026-12-09 against a real local Postgres 16 (not yet Neon itself — no network path to Neon's managed endpoint from the build sandbox used for this stage); full register → login → current-user resolution → logout → revoked-token-rejected round trip passed over an HTTPS client, `hashed_password` confirmed as a real Argon2id hash (not plaintext) via direct DB inspection, and the stored `accesstoken.token` independently re-hashed and compared byte-for-byte against the raw cookie value to confirm §9 #5's hashing is live, not a no-op. Must still be re-run once against the actual Neon instance before Stage 2 is considered to build on a fully proven base. |
| 2 | Cross-origin cookie proven against the actual deployed Vercel/Render split (`SameSite=None`) plus the CSRF origin-allowlist that `SameSite=None` requires (§8) — this is the falsifiable question above, checked for real, not assumed from local `curl` | current |
| 3 | `zxcvbn` password-strength override in `validate_password` (§4, §9 #6) | **done** — verified 2026-12-09 by exercising `UserManager.validate_password` directly (not just reading the diff): `password123` and `Passw0rd!` both score below the threshold and are rejected (confirming score-based, not rule-based — `Passw0rd!` would pass any fixed-rule policy); a 33-character plain-English passphrase with no digits or symbols scores 4/4 and is accepted; a password built from the account's own email is rejected via `user_inputs`; a 129-character password is rejected on length before zxcvbn ever runs (the explicit `max_length=128` passed to `zxcvbn.zxcvbn()` — its own library default is 72, confirmed by reading `zxcvbn/__init__.py` directly — otherwise a 73–128 char password would 500 instead of a clean 400); a 128-character *weak* (repeated-character) password is still rejected on score, confirming the length cap and the score check are independent, not one standing in for the other. The existing Stage 1 suite (unmodified, per Axiom 5) was then re-run against real local Postgres as the Axiom 6 baseline check: all 9 tests pass, including `test_identity_stage1.py`'s full register → login → whoami → logout → revoked-token-rejection round trip through the real ASGI app — confirming the new check is actually live in that request path (its fixed test password scores above the threshold) without breaking the existing round trip. No new automation test was added yet; that needs explicit developer sign-off first per Axiom 5. |
| 4 | Email verification per the gate decision (open item #1); delivery per open item #8 (console log until decided) | **done** — verified 2026-12-10 against the real ASGI app and real local Postgres (not yet Neon itself, same caveat as Stage 1). Built out of order, ahead of Stage 2 (see note below). `on_after_register` confirmed to call `request_verify()` automatically (a fresh registration logs a token without any separate `send` call); full `register → verify-email/confirm → is_verified: true` round trip passed with a real signed JWT, not a stubbed one; a bad token 400s `VERIFY_USER_BAD_TOKEN` and a second confirm of the *same* already-used token 400s `VERIFY_USER_ALREADY_VERIFIED`, confirming the stateless-JWT mechanism (§7's accepted deviation) is still single-use in effect; `verify-email/send` 202s identically for an unknown email and an already-verified one (no enumeration leak, matching `email-verification.md` §6); and — the actual soft-gate claim — an unverified account was confirmed able to fully register and log in (`204` on `/login`), then hit a `current_verified_user`-gated debug route and get `403 {"error": "email_not_verified"}`, with the same account reaching `200` on that same route once verified. The Stage 1 and 3 suites were re-run unmodified (Axiom 5) as the Axiom 6 baseline check first; all 18 passed before any Stage 4 code was written, and all 26 (18 + 8 new) pass now. **Flagged, not fixed:** running this stage was the first time anything actually signs a JWT with `settings.secret_key`, and its dev default is 29 bytes — `pyjwt` raises `InsecureKeyLengthWarning` (RFC 7518 wants ≥32 for HS256) on every token issued. Pre-existing config, out of this stage's scope, but worth a deliberate look before Stage 5 reuses the same secret for password-reset tokens. |
| 5 | Password reset, accepting the stateless-JWT default (§7), plus the session-revocation hook; delivery per open item #8; OAuth-only-account behavior per open item #2, once decided | **done** — 2026-12-11, against the real ASGI app and real local Postgres 16 (not Neon, same caveat as Stage 1). **Question:** after a reset, does every session the user had stop working in all three transports (§13), refresh families included; is the reset token single-use; and does `request` answer identically for a registered and an unregistered email? **Answer:** yes, yes, and yes for status and body — but **not** for timing (see flag below). Routes: `POST /password-reset/request` (`202`, always) and `POST /password-reset/confirm` (`204`; `400 RESET_PASSWORD_BAD_TOKEN` or `400 {code: RESET_PASSWORD_INVALID_PASSWORD, reason}`), re-mounting the library's own logic under §5's paths the same way Stage 4 did for `verify-email/*`. `test_identity_stage5.py` (13 tests) covers: full round trip; token single-use; an older token dying once a newer one is used; a verification JWT refused as a reset token (separate audiences); a weak new password rejected *without* burning the token; identical `202` for unknown email with nothing logged; bearer, cookie and `both` sessions all `401` after reset, refresh tokens included; other users' sessions untouched; a failed reset revokes nothing. Removing the revocation call makes the three transport tests fail, so they test the hook, not just the library. `on_after_update` revokes the same way when `password` is updated, but nothing calls `update()` until Stage 6 — whether a self-service password change should keep the caller's own session is a Stage 6 decision. OAuth-only accounts (open item #2) remain deferred with OAuth; the library fails closed. **Flagged, not fixed:** (1) *timing enumeration* — a registered email takes ~159 ms (median of 15, local) vs ~2 ms for an unknown one, because the library Argon2-hashes the stored hash to build the token's password fingerprint only when the user exists. Status and body are identical, but timing is not. Note `/register` already reveals existence via `409 REGISTER_USER_ALREADY_EXISTS`, so this is consistent with the current overall stance, not a new hole — a decision for whether to equalize (dummy hash, or background the send) or accept until Stage 7 rate limiting. (2) The 29-byte dev `secret_key` (Stage 4 flag) now signs reset tokens too; still dev-only config. (3) Two Stage 4 tests (`test_soft_gate_…`, `test_current_verified_user_allows_…`) had failed since §12 because they still expected `/login` to return a cookie `204`; **fixed 2026-12-11 with sign-off** — they now expect the bearer `200` and send the access token as a header. Backend suite: 69/69. |
| 6 | Account lifecycle: `users/me` update, deactivate (+ token revocation), `logout-all` (§5) | **done** — backend built and tested 2026-12-11 (`adc5e47`, `721e5b6`); this row was still `queued` only because the doc commit predated it. `test_identity_stage6.py` (16 tests) covers the falsifiable question in its own header: does each lifecycle action do exactly what it claims to the user's sessions — a password change leaves only the caller signed in, in the transport they were using; `logout-all` and deactivation leave nobody signed in — and does none of email change, password change, or deactivate work without the current password. Frontend wiring (`identity.ts`, `store/auth.ts`) and the Settings-page UI that calls it (Account & Profile's email change, Security & Login's password change / sign-out-everywhere, Privacy & Data's deactivate) landed with the Settings redesign; see §14 for what's real versus stubbed per bucket. **Not run as part of this doc update:** the backend suite itself needs real local Postgres, which this environment doesn't have — the 16/16 count above is from reading `test_identity_stage6.py` directly, not from executing it here; the frontend suite (70/70, `vue-tsc -b` clean, `npm run build` clean) was actually run. |
| 7 | *Post-milestone:* rate limiting on `/login` and the OAuth callback — gated on the store decision (open item #4); needed before any public launch | queued |
| 8 | *Post-milestone:* Guest mode: `is_guest` flows, conversion routes, collision handling per open item #3 | queued |
| 9 | *Post-milestone:* GitHub OAuth (§6), including the verified-email override | queued |

Stages 1–6 are the milestone's literal scope: sign-up with validation, login/logout with sessions, password hashing and reset, verify email, update and deactivate, and error handling for invalid credentials, duplicates and unverified email. Stages 7–9 are outside the Dec 10 milestone and are not started until 1–6 are done and tested. The `oauth_accounts` table and `is_guest` column are created in Stage 1 only because they come free from the library's base classes and avoid a later migration; no OAuth or guest code is written before Stages 8–9.

Per Axiom 6, Stage 1's only gating decision (§9 #5, token hashing) is now answered, so Stage 1 can start once the baseline is verified; the remaining open decisions gate later stages and can be decided in parallel.

## 11. Cross-Check Against `fastapi/full-stack-fastapi-template`

The reference template's backend was cloned and read against this doc (frontend ignored).

- **Confirmed:** Argon2 via `pwdlib` with a bcrypt fallback and rehash-on-login (`core/security.py`); SQLModel as its ORM (so it is a pattern source, not a drop-in); identical responses for password-recovery whether or not the account exists; one generic message for bad email/password; a dummy hash when the email is unknown.
- **Not adopted:** its session model (stateless HS256 JWT, 8 days, no logout or revocation) and its reset token (email + expiry only, not tied to the current password, so reusable until it expires). §3 and §7 use `fastapi-users`' database sessions and password-fingerprinted reset token instead.
- **Taken from it:** the account-lifecycle shape (`/users/me` update, deactivate/delete, rejecting a duplicate email on update with a 409), added as Stage 6.
- **Absent from it entirely:** email verification, rate limiting, CSRF handling, OAuth and guest mode — nothing in the template backs those parts of this doc.

## 12. Session Transport: Cookie → Bearer (2026-12-10)

> *Reconstructed from the code comments (`auth.py`, `tokens.py`, `client.ts`), which cite this section by number — the section itself was never written into this doc when the bearer commits landed. Correct anything here that misstates the decision.*

WebKit's Intelligent Tracking Prevention blocks all third-party cookies unconditionally, with no exception for `SameSite=None; Secure`, so no cookie-flag combination keeps a cross-site session alive in Safari (Stage 2's E2E skips WebKit for this reason). The session moved to an `Authorization: Bearer` header. Unchanged: the opaque, hashed, DB-backed, revocable token (§3). Added: a 15-minute access token plus a rotating refresh token with reuse detection and a fixed 14-day family expiry (`tokens.py`, `RefreshToken`). Residual risk, flagged in `tokens.py`: both tokens are readable by injected JS.

## 13. Hybrid Transport: Cookie Default, Bearer Fallback, "Both" Toggle (2026-12-11)

**Why.** Cookies are the stronger default where they work — an `HttpOnly` token cannot be read or exfiltrated by injected JS, which closes §12's residual risk. Bearer stays as the fallback because it is the only thing that works in Safari.

**Modes** (same token table, same rotation/revocation in all three):

| Mode | Credential | When |
|---|---|---|
| `cookie` | `HttpOnly` access + refresh cookies; JS holds nothing | default, if the browser keeps cross-site cookies |
| `bearer` | §12 header scheme, unchanged | fallback when it doesn't |
| `both` | the cookie **and** a bearer value, both required | Settings → "Use both cookie and bearer token" |

**Detecting the fallback.** `POST` then `GET /api/identity/session/cookie-probe` sets a throwaway cookie and asks whether it came back — an actual round trip, not user-agent sniffing, and it creates no session, so a "no" leaves nothing behind. Login uses the cookie route only if the probe passes.

**`both`.** The bearer half is `HMAC(SECRET_KEY, cookie token)` — derived, not stored, so no migration. One-way: a bearer lifted by XSS reveals nothing about the cookie, and the cookie alone (e.g. a forged cross-site request) cannot supply the header. The refresh token stays an `HttpOnly` cookie, and the bearer half lives in memory only (never `sessionStorage`).

**Downgrade guard.** All backends read one table, so a `both` token would otherwise authenticate on the plain cookie backend and skip the bearer half. `both` tokens carry a `b.` prefix (part of the hashed value) that the plain strategies refuse; the bearer `/refresh` route refuses a `b.` refresh token without consuming it.

**New routes** (`session.py`): `POST /cookie/login`, `POST /cookie/refresh`, `GET|POST /session/cookie-probe`, `GET /session` (who/which transport), `POST /session/transport` (`cookie` | `both`; mints the new session before revoking the old). Existing `/login`, `/refresh`, `/logout` contracts are unchanged; `/logout` now also clears cookies. The Stage 4 `verify-email/*` routes and `current_verified_user`, deleted by accident in `8d356c8`, are restored from `8d92e62`.

**What this does not do.** It does not stop a script running *in* the page from making requests while it runs, and does not help against a stolen password. Rotating `SECRET_KEY` invalidates `both` sessions only.

**Known limits / open.** The toggle is remembered per browser (`localStorage`), not per account — a per-account setting needs `users/me` (Stage 6). The refresh route is still not rate-limited. Not yet exercised in a real cross-site browser run (the Stage 2 E2E harness would be the place).

**Reload gap (found 2026-12-11, fixed 2026-12-11).** `client.ts` set `transport` to `"bearer"` on load only if tokens were in `sessionStorage`; `cookie` and `both` sessions kept nothing there, so after a reload `transport` was `null`. On the next 401, `tryRefresh` then had no bearer refresh token and gave up instead of calling `/cookie/refresh`, even though a valid refresh cookie existed. In `both` mode the in-memory bearer half was also gone. Masked by the auth store resetting to `"unknown"` on reload and the router sending the user to `/login` regardless — but a plausible mask, not a fix, so it needed closing on its own rather than being left for whoever wires up boot-time rehydration to rediscover independently.

Fixed by no longer treating `transport === null` as "nothing to try": `tryRefresh` now dispatches on transport the other way around — only `"bearer"` short-circuits on a missing `refreshToken` (evidence that *does* survive a reload); `"cookie"`, `"both"`, and `null` all go through `tryCookieRefresh`, which asks `/cookie/refresh` and reads the *response* to learn which kind of session this was (a `204` is plain cookie; a body with `access_token` is `both`, handing back the bearer half the reload erased) rather than trusting a `transport` guess reload had already wiped. Mirrors `cookie_refresh`'s own `is_bound = raw.startswith(BOUND_PREFIX)` — the server doesn't trust a client-asserted transport either, it reads the token's own shape. `GET /session` still reports the transport once a caller is authenticated; this just means the client no longer gives up before reaching it. Boot-time rehydration (calling `GET /session` on app load, still gated on nothing because `users/me`/Stage 6 was never actually the blocker — see `store/auth.ts`) remains open, now unblocked.

**Tested (2026-12-11).** `test_identity_hybrid_transport.py` (26 tests). Question: can a session be used through any transport other than the one it was issued for — in particular, can `both` be downgraded? Answer: no, for every case tried: cookie alone, bearer proof alone, the bound cookie token as a bearer header, a tampered proof, and the cookie with its `b.` prefix stripped all `401`; bearer `/refresh` refuses a bound refresh token without consuming it. Also covers the probe, cookie login/refresh/reuse detection/logout, and transport switching. Mutation-checked: removing the prefix guard, the bearer-refresh refusal, or the HMAC check each makes tests fail. One behaviour documented rather than asserted as a bug: a *plain* cookie session's token is also accepted as a bearer header (both plain backends share one strategy); harmless while the cookie is `HttpOnly`, but a deliberate choice to confirm.

**Frontend tested (2026-12-11).** Question: does the client pick cookie when the probe passes and bearer when it fails, keep each credential only where this section says (nothing in JS for `cookie`, memory-only proof for `both`, `sessionStorage` for `bearer`), and refresh through the matching route — and does the Settings toggle stay unusable, with a reason, when cookies are blocked? Answer: yes. `api.hybrid-transport.spec.ts` (15, fake `fetch`), `settings.view.spec.ts` (7), and 5 additions to `store.auth.spec.ts`. Mutation-checked: skipping the probe, persisting the `both` proof to `sessionStorage`, routing cookie refreshes to `/refresh`, not saving the toggle preference, and not reverting the checkbox on failure each make tests fail. Frontend suite: 57 passed + 1 expected fail.

**Reload gap, re-tested (2026-12-11).** Same falsifiable question as the fix above: does a reloaded page (fresh module, empty `sessionStorage`, `transport` unknown) still refresh through `/cookie/refresh` for a plain cookie session, and still recover the bearer proof for a `both` session? Answer: yes, now — the `it.fails` pin on the first case is gone and it asserts for real; a second case was added for `both` specifically, since the pinned test only checked that `/cookie/refresh` was *attempted*, not that the recovered proof was correctly threaded back onto the retry. Frontend suite: 59 passed, 0 expected fail.

**Boot-time rehydration, built (2026-12-11).** The piece the reload-gap note above left "remains open, now unblocked": `store/auth.ts` gets a new `ensureHydrated()` action, and `router/guards.ts`'s one `beforeEach` now `await`s it before either of its two checks. `identity.ts` gets a thin `getSession()` wrapping `GET /api/identity/session` — `null` on a 401 that survives `apiRequest`'s own refresh-and-retry, the parsed `{email, transport}` otherwise. **Falsifiable question:** does a reloaded page with a genuinely live session (any transport) land on its intended route without a `/login` flash, and does a genuinely logged-out reload still get sent to `/login` — even though the check is now asynchronous? **Answer:** yes. Checked at two levels: `api.hybrid-transport.spec.ts` (4 new cases) exercises `getSession()` against a fake server for a plain 200, a true 401-with-nothing-to-refresh, and — the "any transport" part of the question — a reload that 401s once and then recovers through `/cookie/refresh` (cookie) and through the `sessionStorage` refresh token (bearer); `router.guards.spec.ts` (2 new cases) and `store.auth.spec.ts` (5 new cases) check the guard and the store directly, including that concurrent `ensureHydrated()` calls share one in-flight request rather than issuing `GET /session` repeatedly, and that a session check that itself fails (network down) settles `"unauthenticated"` instead of leaving the guard wedged on `"unknown"` forever. Mutation-checked: removing the guard's `await auth.ensureHydrated()` makes the new guard test fail (confirmed before writing this note, not assumed). Frontend suite: 70 passed, 0 expected fail; typecheck clean.

## 14. Settings Redesign: Per-Bucket Reality (2026-12-11)

The flat `views/settings/SettingsView.vue` (just the §13 transport toggle) is retired and replaced with `SettingsLayout.vue` plus one view per bucket, routed under `/app/settings/*` with the bare path redirecting to `account`. The `{ name: "settings" }` links elsewhere (`AppLayout.vue`'s nav, `HomeView.vue`'s "Manage account" link) needed no change — they still resolve, now to the layout's default child. The header in `AppLayout.vue` and the sidebar in `SettingsLayout.vue` both carry the same "night" surface tokens as `.auth-card` (style.css, §13), closing the gap where the signed-out auth screens and the signed-in app shell shared no visual language.

What exists per bucket, so this table can't go stale the way the Stage 6 row above did — anyone adding a real feature to a bucket should flip its row rather than leave it describing an older state:

| Bucket | Real | Stub |
| --- | --- | --- |
| Account & Profile | Email change (Stage 6 `PATCH /users/me`) | Display name, username, display preferences — no matching column exists on `User` (`identity/models.py`) |
| Security & Login | Password change (Stage 6 `POST /users/me/password`); the §13 "use both" toggle, moved here verbatim; "sign out everywhere" (Stage 6 `POST /logout-all`) | Two-factor auth; a per-device session *list* (only all-at-once sign-out exists); connected/OAuth accounts (Stage 8, queued) |
| Notifications | — | Everything — no notification system (email, push, or in-app) exists anywhere in this doc's stage table |
| Privacy & Data | Account deactivation (Stage 6 `DELETE /users/me`) — labeled and explained as deactivation, not deletion, since open decision #7 is "no hard delete" | Profile visibility; data export |
| Appearance & Preferences | — | Theme, language, time zone, regional format — one fixed theme and one locale exist today |
| About | App version (`__APP_VERSION__`, from `package.json` via `vite.config.ts`); contributor list (`scripts/generate-contributors.mjs`, from `git log`); Acknowledgements (`scripts/generate-licenses.mjs`, from each dependency's installed `package.json`) — both generators wired into `npm run build` so neither file can go stale relative to what's actually shipped | Privacy Policy and Terms & Conditions are placeholder text behind a `StubPageNotice`, not missing functionality — they need real legal copy before this app is shown to anyone outside the dev console |

Every stub uses `StubToggle`/`StubSelect`/`StubAction` (`components/settings/`), which render the control inert with a reason rather than letting it silently accept input that goes nowhere — same reasoning as this doc's own preference for saying "queued" over implying a stage is further along than it is.

**Verified 2026-12-11** (frontend only — this environment has no Postgres, so the backend suite cited in the Stage 6 row above was read, not executed, as that row says): `npx vitest run` — 70/70 passing, including `security-login.view.spec.ts` (the moved §13 toggle tests, 7/7, now mounted against `SecurityLoginView.vue` with a real router rather than the retired flat view); `vue-tsc -b` clean; `npm run build` clean, each bucket view landing as its own chunk in `dist/assets/` — confirming the router actually reaches them, not just that they typecheck in isolation.
