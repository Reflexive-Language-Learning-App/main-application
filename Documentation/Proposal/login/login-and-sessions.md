# Login, Logout & Session Model

**Status:** Proposal (Under Review)
**Location:** `Documentation/Proposal/login/login-and-sessions.md`
**Related Docs:** `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/architecture.md`, `Documentation/Proposal/pre_implementation_decisions.md` (§4, Cross-origin auth)
**Depends on:** nothing else in this folder. Everything else in `login/` depends on the session model defined here.

---

## 1. Job of This Doc

One job only: what happens when someone submits email + password, what the server hands back, how that session is kept alive, and what logging out actually does server-side. Registration, OAuth, email verification, password reset, and guest conversion are each their own doc in this folder — this one is the foundation they all sit on.

## 2. References Checked

| Source | What it answered here |
| :--- | :--- |
| **Directus** (`app/src/auth.ts`, `app/src/router.ts`) | Same frontend stack (Vue 3 + Pinia + Vue Router). Token-expiry-in-memory pattern, centralized route guard, idle-aware refresh. |
| **Plane** (`apps/api/plane/authentication/session.py`, `rate_limit.py`) | Production Django SaaS. Session model (server-side, revocable), Origin-allowlist CSRF for a cookie-authenticated SPA, per-IP rate limiting on auth endpoints specifically. |

## 3. Session Model: Server-Side, Revocable

A stateless, self-contained JWT refresh token has no revocation story: once issued, it's valid until its TTL expires regardless of what the server later decides, because there's nothing server-side to delete. That makes `logout` cosmetic — it clears a cookie in one browser, but a copy of the token (XSS, a proxy log, a shared device) stays live.

**Decision: the refresh token is an opaque, random value backed by a `sessions` table.**

```sql
sessions (
  id              uuid primary key,
  user_id         uuid references users(id) not null,
  refresh_token_hash text not null,   -- hash, never the raw token, per password-storage discipline
  created_at      timestamptz not null default now(),
  expires_at      timestamptz not null,
  revoked_at      timestamptz,
  last_seen_ip    inet,
  user_agent      text
)
```

Verified against Plane's `BaseSessionAuthentication`, which sits on Django's own server-side session store — the cookie holds only an opaque ID, auth state lives server-side. This gives three things a JWT can't, for free: a real `logout` (`UPDATE sessions SET revoked_at = now()`), "log out this device" vs. "log out everywhere" (`WHERE id = ?` vs. `WHERE user_id = ?`), and a hook for `password-reset.md` to revoke every other session on password change.

**Cost, stated plainly:** a DB read on every `/refresh`, not just every `/login`. Given this app's expected login volume, that's not a real tradeoff — but it does interact with Neon's scale-to-zero cold-start concern already flagged in `pre_implementation_decisions.md` §5, so the `/refresh` query needs to be cheap (indexed on `id`, nothing else) and that connection-pooling question needs resolving before this ships at any real scale.

## 4. Access Token

Short-lived (proposed: 15 min), issued fresh on every successful `/login` or `/refresh`, held only in a Pinia store in memory — never `localStorage`/`sessionStorage`, which any injected script can read. This app already has a non-trivial XSS surface (third-party `edge-tts` audio, Pixabay/Unsplash images, user-pasted Lyric Lab text), so this isn't a theoretical concern.

Per Directus's pattern: the frontend stores the token's *expiry timestamp*, not a timer, and checks `Date.now() < expiry - margin` before firing a refresh — so concurrent components don't each independently trigger a refresh race. Per Directus's idle-handling: the refresh check is suspended when the tab is backgrounded and resumed on focus, which matters specifically because `ReflexArena`'s sprint loop is latency-sensitive (`pre_implementation_decisions.md` §10) — a background timer firing mid-sprint is exactly the main-thread contention that doc already warns about.

## 5. Error Messages: Generic, On Purpose

Plane's `EmailProvider` returns distinct codes — `USER_DOES_NOT_EXIST` vs. `AUTHENTICATION_FAILED_SIGN_IN` — which tells an attacker whether an email is registered. Directus coalesces both into one message.

**Decision: follow Directus.** The HTTP response and UI message are identical (`"incorrect email or password"`) whether the email doesn't exist or the password is wrong. The *internal* error code can still distinguish them for logging/metrics — the constraint is only that the distinction never reaches the client. (`registration.md` and `password-reset.md` each make their own call on this same question, since the threat model differs per endpoint — see those docs.)

## 6. Rate Limiting

Not in scope of either library reference (Directus and `fastapi-users` both assume it's handled elsewhere). Plane's `AuthenticationThrottle` is the concrete pattern adopted: a per-IP limit (configurable, default `10/minute`) in front of `/login` specifically, checked before any database access, returning `429` with a distinct error code. Applies to `/login` and, per `oauth-providers.md`, the OAuth callback routes — not a blanket global rate limit.

## 7. CSRF on a Cross-Origin, Cookie-Authenticated SPA

Once `pre_implementation_decisions.md` §4 forces the refresh cookie to `SameSite=None` (required for the Vercel-frontend / Render-backend split), `SameSite` alone stops blocking cross-site requests. Plane's answer: no classic CSRF token for the SPA — instead `enforce_csrf()` checks the request's `Origin` header against an allowlist of the product's own known origins (or same-origin) for every unsafe method, rejecting anything else including the opaque `"null"` origin.

**Adopted.** The allowlist is the frontend's deployed origin(s). This becomes load-bearing, not defense-in-depth, the moment §4 is resolved in favor of cross-origin cookies.

## 8. Centralized Route Guard

One `router.beforeEach` checks `to.meta.public`; unauthenticated access to a non-public route redirects to `/login?redirect=<path>`, which the login form reads back out on success (`navigate-after-login.ts`). No individual view decides its own authorization. Per `architecture.md`'s own vertical-slice convention and Axiom 4, this guard is written once, in one place, and audited as a unit — not reimplemented per view.

This guard is *not* strictly binary for this product, because of guest mode — see `guest-account-migration.md` for the third state (`guestAllowed`) this table needs.

## 9. Wire Contract

```
POST /api/identity/login                 [rate-limited, §6]
  body: { email: string, password: string }
  200  → creates a `sessions` row (§3); sets HttpOnly opaque refresh cookie;
         body: { access_token: string, expires_in: int }
  401  → { error: "invalid_credentials" }   # identical for unknown-email and wrong-password (§5)
  429  → { error: "rate_limit_exceeded" }

POST /api/identity/refresh
  (refresh cookie required, no body)
  200  → validates the `sessions` row is not revoked/expired; issues new access token
  401  → session invalid/revoked/expired → frontend routes to /login?redirect=<path>

POST /api/identity/logout
  (refresh cookie required)
  200  → sets `sessions.revoked_at = now()` — a real revoke, not just a cleared cookie (§3)

POST /api/identity/logout-all
  (refresh cookie required)
  200  → revokes every `sessions` row for the authenticated user
```

**Implementation note (interim, as built — `Documentation/Implementation/Identity & Auth — Initial Implementation on fastapi-users.md` §3/§7/§9):** `/login` succeeds with a bare `204` and a `Set-Cookie` header, not a `200` with `{access_token, expires_in}` in the body — the single-opaque-session-cookie design (§3's note on `DatabaseStrategy`, already documented there) has no separate access token to return. On failure it's `400 {detail: "LOGIN_BAD_CREDENTIALS"}`, not `401 {error: "invalid_credentials"}` — both the status code and the body shape differ, though the *generic-regardless-of-cause* behavior §5 asks for does still hold (verified directly: unknown-email and wrong-password both produce the identical `400`). `/refresh` as its own endpoint doesn't exist in the interim build at all — `DatabaseStrategy` re-validates the same cookie on every request instead of issuing short-lived access tokens to refresh. The error-shape gap (`detail` vs `error`) is shared project-wide and tracked once, centrally, in the Implementation doc rather than per-doc.

## 10. Frontend Shape

```
Source-code/Frontend/src/
  router/guards.ts            # §8's beforeEach
  store/auth.ts                # Pinia: accessToken, expiresAt, user, authenticated
  composables/useAuth.ts        # login(), logout(), refresh() — wraps the typed API client
  views/identity/login/
    LoginView.vue
    LoginForm.vue
    navigate-after-login.ts
```

## 11. Open Items

1. **Resolve `pre_implementation_decisions.md` §4** (cross-origin cookie strategy) — §7's CSRF model and §3's cookie flags both depend on the answer.
2. **Connection pooling for the `/refresh` read** (§3) against Neon's scale-to-zero/pooled-endpoint model — `pre_implementation_decisions.md` §5.
3. **Pin the password hashing scheme** (Argon2id recommended; bcrypt acceptable) — not yet in `tech_stack.md`.
4. Per [Axiom 6](../../Foundational/project_axioms.md) / [Axiom 5](../../Foundational/project_axioms.md): confirm baselines pass before this slice starts; any new test needs explicit sign-off before being written.
