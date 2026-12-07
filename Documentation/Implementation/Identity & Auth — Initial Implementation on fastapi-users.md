# GitHub drafts — Login & Account Handling (Email)

Milestone: **Login & Account Handling (Email)** (due Dec 10, 2026)

---

## Pull request

**Base:** `main` ← **Compare:** `rajkumar-work` (0 commits behind `main` at time of writing)

**Title:** Docs: Identity & Auth initial implementation plan on fastapi-users

**Body:**

Adds the staged implementation plan for the Login & Account Handling (Email) milestone, built on `fastapi-users` as an interim implementation. The custom design in `Documentation/Proposal/login/` stays the long-term target.

Docs only — no code or tests changed.

What the doc settles:
- Database-backed sessions via `CookieTransport` + `DatabaseStrategy`, with tokens stored as `sha256(token)`.
- `zxcvbn` for password strength (`validate_password` override).
- Deactivate by default; hard delete is a later, opt-in action.
- Rate-limit store: Postgres now, Redis before production.
- OAuth and guest mode are out of the initial implementation.
- Cross-checked against `fastapi/full-stack-fastapi-template` (backend only).

Still open: the soft vs. hard email-verification gate needs a team decision before Stage 4.

---

## Issues

Each issue: add to the milestone. Stages are done one at a time, in order (Axiom 4); confirm the baseline is healthy first (Axiom 6).

### 1. Stage 1: DB layer, models and session-based register/login/logout

Create `app/core/db.py` (async engine, session dependency, `Base`), the `User`/`OAuthAccount` models and the first Alembic migration. Wire `fastapi-users` with `CookieTransport` + `DatabaseStrategy` over an access-token table that stores `sha256(token)`.

**Falsifiable question:** does register → login → get current user → logout work against the real Neon Postgres, with the token hashed in the table?
**Done when:** the round trip passes as a backend test and manually against Neon.

### 2. Stage 2: Cross-origin cookie and CSRF origin allowlist

Set `SameSite=None; Secure` and add Origin-allowlist middleware for unsafe methods.

**Falsifiable question:** does the session cookie survive a real Vercel → Render request?
**Done when:** verified against the deployed pair, not only local `curl`. Depends on #1.

### 3. Stage 3: Password strength with `zxcvbn`

Override `UserManager.validate_password(password, user)`: use `zxcvbn` with the email as `user_inputs`, cap at 128 characters, return `password_too_weak` below the threshold. Add `zxcvbn` to `tech_stack.md`.

**Done when:** weak and email-derived passwords are rejected on register, reset and password change.

### 4. Stage 4: Email verification

Blocked on the team decision: soft gate (leaderboard only) vs. hard gate, plus the list of gated actions. Implement per that decision, including a structured `403 email_not_verified` for gated routes.

**Done when:** verify-email send/confirm works and unverified users get the agreed behavior.

### 5. Stage 5: Password reset and session revocation

Accept the library's JWT reset tokens. Add the `UserManager` hook that deletes a user's access tokens on reset and on password change.

**Done when:** after a reset, previously issued sessions no longer work.

### 6. Stage 6: Account lifecycle

`GET`/`PATCH /users/me` via `get_users_router()` (an email change resets `is_verified`), self-deactivate (`is_active=false` + token deletion), and `logout-all`.

**Done when:** a deactivated user can no longer log in and has no live sessions.

### 7. Decision: email delivery provider

Verification and reset both send email, and the doc does not name a provider. Pick one (SMTP, Resend or similar). Until then, log emails to the console in development.

**Needed before:** Stages 4 and 5 can be tested end to end.

---

### Post-milestone (do not add to this milestone)

- Rate limiting on `/login` (Postgres counter table; Redis before production).
- Guest mode and the guest/existing-account email collision.
- GitHub OAuth, including the verified-email override and the OAuth-only-account reset decision.
