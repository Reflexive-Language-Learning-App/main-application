# OAuth Providers — GitHub Now, Google & Apple Later

**Status:** Proposal (Under Review)
**Location:** `Documentation/Proposal/out-of-scope-for-v1/login/oauth-providers.md`
**Related Docs:** `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/tech_stack.md`
**Depends on:** `Documentation/Foundational/design-notes.md` (session issuance on successful OAuth login is identical to password login — `login-and-sessions.md` shipped and was retired there; see that doc's Identity & Auth section).

**Status note (2026-12-11):** §3's `users`/`oauth_accounts` schema split has already shipped (it came free from `fastapi-users`' base classes, built in Stage 1 to avoid a later migration) — see `Foundational/design-notes.md`. Everything else below (the OAuth routes themselves, the verified-primary-email check in §5, Google/Apple in §9) has not and remains open; see `Documentation/Implementation/out-of-scope-for-v1/Identity & Auth — Remaining Work (Rate Limiting, Guest Mode, GitHub OAuth).md` (Stage 9, and its "Gap that must be closed before Stage 9 ships" section) for the active ladder.

---

## 1. Job of This Doc

One job: the schema and provider-adapter shape that let GitHub ship now and Google/Apple be added later as pure additions — no migration, no touching shared login code. Nothing about email/password itself lives here.

## 2. References Checked

| Source | What it answered here |
| :--- | :--- |
| **`fastapi-users`** (`SQLAlchemyBaseOAuthAccountTableUUID`) | Same backend framework + ORM as `tech_stack.md` (FastAPI, SQLAlchemy 2.0 async). The canonical schema split in our exact framework's idiom. |
| **Plane** (`authentication/adapter/oauth.py`, `provider/oauth/github.py`) | Production SaaS already shipping GitHub + Google on one codebase. The provider-adapter abstraction, and a real, cited CVE-class bug in naive GitHub email handling. |
| **Supabase Auth / GoTrue** (`internal/models/identity.go`) | The engine family behind `tech_stack.md`'s own "Neon Auth." A more general version of the same schema split — worth knowing even if not adopted outright. |

## 3. Schema: Users and OAuth Accounts Are Separate Tables

Three independent systems, two frameworks, converge on the same shape:

- `fastapi-users` ships `SQLAlchemyBaseUserTableUUID` and `SQLAlchemyBaseOAuthAccountTableUUID` as two tables with a one-to-many relationship, plus `associate_by_email` on its OAuth router.
- Plane has one `User` row per person and a separate `Account` row per `(user, provider, provider_account_id)`, written by one shared `create_update_account()` called identically by every provider.
- GoTrue generalizes furthest: even email/password is just another row in a single `identities` table (`provider = "email"`), not a special case on `users` at all.

**Decision for V1: the `fastapi-users`/Plane split, not GoTrue's full generalization.**

```sql
users           (id, email, password_hash NULL, ...)
oauth_accounts  (id, user_id references users(id), provider, provider_account_id,
                 access_token, refresh_token, access_token_expires_at,
                 created_at, last_connected_at,
                 unique (provider, provider_account_id))
```

`password_hash` is nullable from day one — a GitHub-only user having no password is a normal state, not a workaround. GoTrue's fully-unified `identities` table (treating password as just another provider) is a legitimately cleaner long-term shape, but it's more abstraction than V1 needs (Axiom 4): adopting it now buys nothing that `oauth_accounts` + a nullable `password_hash` doesn't already deliver for the stated GitHub-now/Google-Apple-later roadmap. Worth revisiting only if a provider shows up that doesn't fit the OAuth2 shape at all (e.g. SSO/SAML) — not a near-term concern.

This is what makes the roadmap actually work: adding Google or Apple is a new row shape in the *same* `oauth_accounts` table and one new provider adapter (§4). `users` and every query against it never change.

## 4. Provider-Adapter Shape

Plane's `OauthAdapter` base class defines `get_user_token()`, `get_user_response()`, and `create_update_account()` exactly once; each provider subclass (`github.py`, `google.py`, ...) supplies only its own OAuth URLs, scopes, and response-field mapping. The shared `complete_login_or_signup()` — new-vs-existing-user-by-email, rejecting deactivated/bot accounts — is written once and used by every provider, including email/password.

```
modules/identity/oauth/
  base.py      # shared adapter: state validation, create_update_account(), complete_login_or_signup()
  github.py      # first and only provider for now
  # google.py, apple.py — added later as new files; base.py does not change
```

## 5. GitHub-Specific Requirement: Verified Primary Email Only

GitHub's `/user` endpoint does **not** return email by default — a second call to `/user/emails` is required. Plane's implementation filters specifically for `primary: true` **and** `verified: true`, citing GHSA-7j95-vh8g-f365: without the `verified` check, an attacker can set an arbitrary unverified "primary" email on their own GitHub account and take over any existing account registered under that address, since the relying app trusts an email GitHub never confirmed.

**Non-negotiable requirement, not a nice-to-have:** the GitHub adapter must call `/user/emails` and reject login (`OAUTH_PROVIDER_UNVERIFIED_EMAIL`) if no verified-primary entry exists. This email is also the join key for account linking (§6), so it has to be one GitHub itself verified, not merely one it reports.

## 6. Account Linking by Verified Email

Both `fastapi-users` (`associate_by_email`) and Plane (`User.objects.filter(email=email).first()`, used identically regardless of provider) link a new provider login to an existing account when the verified email matches, rather than erroring or creating a silent duplicate.

**Adopted.** If a GitHub-verified email matches an existing email/password account, the GitHub login attaches to that account. Without this, a user who registered with email/password and later tries "Sign in with GitHub" using the same address ends up with two disconnected accounts and loses their FSRS state/sprint history on one of them — a direct Axiom 1 violation. This is also the mechanism that makes adding Google/Apple safe later for users who already have any other credential on file.

## 7. OAuth CSRF: Single-Use Server-Side `state`

Plane stores a random `state` server-side at redirect time and compares it at callback with `secrets.compare_digest` (constant-time) before deleting it — single-use, not replayable.

**Non-optional.** Without it, the callback is a straightforward CSRF/session-fixation target independent of how careful the rest of the flow is.

## 8. Wire Contract

```
GET  /api/identity/oauth/github/authorize           [rate-limited, per login-and-sessions.md §6]
  302 → redirects to GitHub's authorize URL; stores single-use `state` server-side (§7)

GET  /api/identity/oauth/github/callback?code&state  [rate-limited]
  — validates `state` (§7); exchanges `code` for a GitHub access token;
    fetches /user then /user/emails, requires verified-primary (§5);
    runs complete_login_or_signup() (§4) — creates or links a `users` row and an
    `oauth_accounts` row (§3)
  200 → same session/cookie contract as POST /identity/login (see login-and-sessions.md §9)
  401 → { error: "oauth_provider_unverified_email" } | { error: "oauth_provider_error" }
```

**Implementation note (interim, anticipated — this slice is Stage 9, not yet built; see `Documentation/Implementation/out-of-scope-for-v1/Identity & Auth — Remaining Work (Rate Limiting, Guest Mode, GitHub OAuth).md`):** the success case already inherits the shipped session model's own shape (`Foundational/design-notes.md`) — a `204`/cookie, not a `200` body. For errors, `fastapi_users.get_oauth_router()`'s own `ErrorCode` entries (`OAUTH_NOT_AVAILABLE_EMAIL`, `OAUTH_USER_ALREADY_EXISTS`, `OAUTH_INVALID_STATE`) come back as `{detail: "..."}`, not this doc's `{error: "oauth_provider_unverified_email"}` / `{error: "oauth_provider_error"}` — and the verified-primary-email check itself (§5 above) is the custom override this doc already calls out as non-negotiable, so its specific rejection code isn't one of the library's own `ErrorCode` values at all; it has to be added, and its wire shape decided, as part of that override. Noted ahead of Stage 9 so this isn't discovered per-feature later (Axiom 6).

## 9. Open Items

1. **Register a GitHub OAuth App** and decide where `client_id`/`client_secret` live (env vars vs. secrets manager) — external prerequisite, not a code task.
2. **Confirm `login-and-sessions.md` §4's cross-origin cookie decision** before the callback redirect's cookie flags can be finalized.
3. Per Axiom 4: Google and Apple adapters are explicitly **not** being built now — this doc exists so adding them later doesn't require touching `base.py` or the `users` table.
