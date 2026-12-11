# Identity & Auth — Remaining Work (Rate Limiting, Guest Mode, GitHub OAuth)

Dec 11, 2026 · rajkumar-work

The Dec 10 "Login & Account Handling (Email)" milestone (stages 1–6: register, login/logout/sessions, password hashing and reset, email verification, account lifecycle) is done and has been retired per the lifecycle rule — its decisions and why now live in `Documentation/Foundational/design-notes.md`, and the compromises made to ship it in `Documentation/Foundational/out-of-scope-for-v1/identity-auth.md`. This doc is what's left of the original `Identity & Auth — Initial Implementation on fastapi-users.md` ladder: the three stages that were explicitly out of the Dec 10 milestone's scope, plus a few flags carried over from the shipped work that are still genuinely unresolved rather than closed by shipping.

## Falsifiable question for this remaining slice

Per `AGENTS.md`: does GitHub OAuth, guest mode, and per-IP rate limiting each work end-to-end against the real Neon/asyncpg Postgres and the real Vercel→Render cross-origin split — not just "the route exists and `/docs` renders"? Not yet answered; none of stages 7–9 below are started.

## Stage ladder

| Stage | Scope | Status |
| --- | --- | --- |
| 7 | Rate limiting on `/login`, the OAuth callback, and `verify-email/send` + `verify-email/confirm` (the last two already ship live and unguarded today) — gated on the store decision below | queued |
| 8 | Guest mode: `is_guest` flows, conversion routes, collision handling per the open decision below (`is_guest` column itself already shipped in Stage 1) | queued |
| 9 | GitHub OAuth (schema already shipped in Stage 1), including the verified-primary-email override required before shipping — see gap below | queued |

No stage here is started until a Stage 1–6 baseline re-run confirms the shipped milestone is still healthy (Axiom 6).

## Gap that must be closed before Stage 9 ships, not after

`fastapi-users`' default OAuth flow trusts whatever email the provider's user-info response returns; it does not independently call GitHub's `/user/emails` to confirm `verified: true`. `oauth-providers.md` §5 treats this check as non-negotiable (GHSA-7j95-vh8g-f365: an attacker-controlled unverified "primary" email must never be trusted as an account-linking key). This needs an explicit override on the OAuth callback — using the library does not make the check optional, it just isn't where `fastapi-users` happens to put it by default.

## Open decisions carried over, not resolved by shipping stages 1–6

1. **OAuth-only account + password reset** (`password-reset.md` §6) — `forgot_password()` currently raises when `hashed_password` is unset (no password to reset); the library fails closed but the product choice — silently no-op vs. letting the reset flow set a first password — needs an explicit (a)/(b) call once Stage 9 lands.
2. **Guest/existing-account email collision** (`guest-account-migration.md` §5) — no reference codebase examined has an answer, because none has a guest that accumulates meaningful progress before converting. Needs resolving before Stage 8 starts.
3. **Rate-limit store** — decided in principle (Postgres counter table for now, Redis only if load/latency later warrants it); not yet built, since rate limiting itself is Stage 7.
4. **Wire-contract shape** — every shipped endpoint returns `fastapi-users`' `{detail: "SCREAMING_SNAKE_CODE"}` shape, not the `{error: "snake_case_code"}` shape the original proposal docs specified. Standardizing on `detail` project-wide, or adding a response-shaping layer, is still an open call — worth deciding before the frontend is built against either shape in earnest for the OAuth/guest routes.
5. **Real email delivery provider** — console-log stand-in is in place for verification and reset; a real provider (SMTP, Resend, or similar) must be decided before this ships to anyone outside the dev console.
6. **Register auto-login** — registration currently requires a separate, explicit `POST /login` after `201`; whether to add an auto-login hook (one request) or keep the two-step flow and update the (now-retired) proposal's wire contract to match is still an open UX call, unrelated to stages 7–9 but never decided.
7. **Dev `SECRET_KEY` length** — the current dev default is 29 bytes; `pyjwt` raises `InsecureKeyLengthWarning` on every token issued (RFC 7518 wants ≥32 for HS256) since it now signs verification and reset tokens. Pre-existing config, worth a deliberate look before any of stages 7–9 reuse the same secret further.
8. **Password-reset timing enumeration** — a registered email takes materially longer to process than an unknown one, because the library Argon2-hashes the stored hash to build the token's fingerprint only when the user exists. Status and body are identical; timing is not. `/register` already reveals existence via its own `409`, so this isn't a new hole, but equalizing it (dummy hash, or background the send) vs. accepting it until Stage 7 rate limiting is still an open call.

## Rules for this doc

Per `../Proposal/README.md` and `../README.md`'s lifecycle rule: this is one ladder (stages 7–9), each stage finished and tested before the next (Axiom 4). When stage 9 ships, re-run the Stage 1–6 baseline once more as the exit check, then move the decisions and why into `../Foundational/design-notes.md` (new or extended Identity & Auth section) and delete this doc.
