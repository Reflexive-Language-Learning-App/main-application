# Design Notes

Settled decisions that graduated out of `Implementation/` once their slice shipped, kept here per the [lifecycle rule](../README.md) as "decisions and why" — not a build log. One section per graduated slice; the proposal docs and implementation ladder that produced each section were deleted when it was written (full discovery/reference material and the day-to-day build narrative live in `git log`/`git show` on this file's own history, not here).

## Identity & Auth (V1: email/password, sessions, verification, reset, account lifecycle)

Graduated 2026-12-11 from `Documentation/Proposal/login/{login-and-sessions,registration,email-verification,password-reset}.md` and `Documentation/Implementation/Identity & Auth — Initial Implementation on fastapi-users.md` (stages 1–6, the Dec 10 "Login & Account Handling (Email)" milestone). GitHub OAuth, guest mode, and rate limiting were **not** part of this milestone and have not shipped — see `Documentation/Proposal/out-of-scope-for-v1/login/{oauth-providers,guest-account-migration}.md` (still open) and `Documentation/Implementation/out-of-scope-for-v1/Identity & Auth — Remaining Work (Rate Limiting, Guest Mode, GitHub OAuth).md` (the active ladder) for those.

**Library:** built on `fastapi-users` (async SQLAlchemy 2.0) rather than a hand-rolled session stack, after Neon Auth was ruled out — Neon's own docs state a standalone Vercel frontend / Render backend on different domains (this project's exact split) isn't supported, because its managed session cookie can't be shared cross-domain in that topology ([Neon Auth roadmap](https://neon.com/docs/auth/roadmap), [About Managed Better Auth](https://neon.com/docs/auth/about), as of 2026-12-07). `fastapi-users` was chosen because it already matches this project's real backend (plain async SQLAlchemy, not the SQLModel a reference template used) and already produces the `users`/`oauth_accounts` split this project had independently settled on.

**Schema** (`app/modules/identity/models.py`): `User` (`SQLAlchemyBaseUserTableUUID` — `id`, `email`, `hashed_password`, `is_active`, `is_superuser`, `is_verified`) plus one added column, `is_guest: bool` (default `False`, for the not-yet-built guest mode). `OAuthAccount` (`SQLAlchemyBaseOAuthAccountTableUUID`, unique on `(provider, provider_account_id)`) exists now so GitHub OAuth is a pure addition later, not a migration.

**Session model:** a single opaque, random, DB-backed token (`DatabaseStrategy`) — not a stateless JWT — so logout and revocation are real server-side state changes, not just a cleared cookie. The raw token is never stored: only `sha256(token)` is persisted, looked up by hash on read, since the token is itself 256 bits of `secrets.token_urlsafe()` randomness (nothing to brute-force, so no slow hash needed). Password hashing is `pwdlib`'s default, Argon2id primary with a bcrypt fallback/upgrade path.

**Transport:** cookie by default (`HttpOnly`, `Secure`, `SameSite=None` for the Vercel↔Render cross-origin split), because an `HttpOnly` cookie can't be read by injected JS. Bearer (`Authorization` header, 15-min access token + rotating refresh token with reuse detection and a 14-day family expiry) is the fallback, because WebKit's Intelligent Tracking Prevention blocks all third-party cookies unconditionally and no cookie-flag combination survives Safari. A `both` mode (bearer value = `HMAC(SECRET_KEY, cookie token)`, derived not stored) exists as a user-toggleable option under Settings → Security & Login, with a `b.`-prefix downgrade guard so a `both` token can't be replayed on the plain backends. The frontend detects which transport to use with a throwaway cookie round-trip (`cookie-probe`), persists only the account's last-known session kind (not the raw credential) across reloads, and rehydrates it on boot via `store/auth.ts`'s `ensureHydrated()` before the router's first navigation guard runs — closing the gap where a reload with a live cookie or `both` session briefly looked logged out.

**Password strength:** score-based (`zxcvbn`, PyPI package, not `zxcvbn-python`), not rule-based, scoring the email as a `user_inputs` penalty, capped at 128 characters before `zxcvbn` runs. Runs on register, reset, and password change.

**Email verification:** soft-gated — an unverified account can fully register and log in; verification is required per-route as routes need it (`current_verified_user`), first by the profile and Immersion routes, and by ranked leaderboard submission once that route exists. Mechanism is `fastapi-users`' own stateless, signed JWT (self-invalidating when the password changes), accepted over the DB-backed single-use design originally proposed: functionally still single-use in effect, the only real loss is bulk/audit revocation, which nothing in V1 needs.

**Password reset:** same stateless-JWT mechanism as verification; a successful reset (and any password change) revokes every access token and refresh-token family the account holds, across all three transports — this is a tested hook (`tokens.revoke_all_sessions_for_user`), not incidental library behavior. Request/confirm responses are identical whether or not the email is registered (no enumeration leak).

**Registration:** duplicate email is a specific, user-facing `409`/`400` (an account owner is told their email is taken; this isn't an enumeration leak the way a login error would be). Registration does **not** auto-log-in the caller — a separate `POST /login` is required — left as an explicit open UX call rather than silently decided either way.

**Account lifecycle (`/users/me`):** self-service email change (re-triggers verification), password change (revokes every other session, keeps the caller's own), "sign out everywhere," and deactivation. Deactivation only — hard delete is a deliberately separate, not-yet-built, opt-in action pending a data-retention/cascade policy.

**Wire contract shape:** every endpoint returns `fastapi-users`' own `{detail: "SCREAMING_SNAKE_CODE"}` error shape (sometimes nested, e.g. `{detail: {code, reason}}`), not the `{error: "snake_case_code"}` shape the original proposal specified. This has been true since the first endpoint shipped. **Still an open decision** (not settled by shipping): standardize on `detail` going forward, or add a response-shaping layer — tracked as a carried-over flag in the active implementation ladder, not resolved here.

**Settings UI:** account/session controls live under `/app/settings/*` (`SettingsLayout.vue` + one view per bucket — Account & Profile, Security & Login, Notifications, Privacy & Data, Appearance & Preferences, About), replacing the single flat settings view. Each control is either real or an inert `Stub*` component with a stated reason — never a silently-accepted no-op.

## Track A (Immersion): V1 core loop, TA-1 to TA-3

Graduated 2026-12-21 from the [Track A ladder](../Implementation/Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md), which tracks subsequent stages. Accepted V1 cuts and values to revisit are in [`out-of-scope-for-v1/track-a.md`](out-of-scope-for-v1/track-a.md).

The mixed session and shortcut below describe the original TA-3 flow. For current Learn and Review behaviour see [TA-3.5](#ta-35-topic-lessons).

**Scheduling (TA-1).** `py-fsrs` is pinned `>=6,<7` and used only through `immersion/scheduling/review.py`, so a library change stays in one file. Retention 0.9, learning steps 1 and 10 min, relearning 10 min; fuzzing is on in production and off in tests. `now` is always passed in. A session is at most 20 words with at most 8 new: due reviews first (most overdue first), then new words (most common first). The 40/30/30 quotas round by largest remainder with ties to due reviews, and unused quota goes to due reviews. Answer checking is NFC plus `lower()`, accent strict, in `app/core/answer_rules.py`; `casefold()` is not used because it would not match the browser.

**Learner state (TA-2).** `user_word_progress`, `review_logs` (append-only) and `user_language_state` belong to `Immersion`; other modules call its functions. Rows reference the stable `vocabulary.id`, so a re-seed keeps progress. No cascade, because hard delete does not exist.

**Core loop (TA-3).** The server grades and rates; the client reports the typed answer and timing. Response time runs from the prompt appearing to the first keystroke, which measures recall more than typing speed.

| Answer | Rating |
|---|---|
| Wrong or skipped | Again |
| Correct, over 1.5 s and over 1.5x the learner's median (needs 15 samples of the last 50) | Hard |
| Third or later consecutive fast answer: 1.5 s or less, no deleting, not just studied | Easy |
| Any other correct answer | Good |

Easy needs a run because one quick answer is weak evidence, and a fixed bar because a consistently quick learner never beats their own median. A new word offers "I know this one" so known material can be skipped through; an answer typed just after seeing the word never counts as fast. The 1.5 s bar is an inference from a [native-language typed picture-naming study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5880862) (Spanish median 1198 ms), not a measured translation threshold.

A client-made `answer_id` and a per-learner lock stop a retry or second tab scheduling a word twice; a word that is not due is rejected. Identity exports `current_user` (signed in, active, verified) from `identity/profiles.py`, which also serves `GET /api/identity/profile`.

**Module access and languages.** Immersion reaches Content and Identity only through their package roots, which return plain data: `content.get_words`, `list_languages`, `list_words` and `words_in_language`, and `identity.current_user_id`. It never imports their models or joins their tables; `test_immersion_boundaries.py` fails if it does. Which language to study comes from the request, defaulting to the first language that has vocabulary, and the screen takes the language from each word. Language-specific input helpers (the extra-letter buttons) live in one registry, `Frontend/src/lib/immersion/languages.ts`.

## TA-3.5 Topic lessons

**Development complete.** [Release checks](../../Source-code/Tests/track-a-reliability.md#release-checks) and a next-day learner trial remain open. A browser pilot demonstrated resumption, but it did not measure retention.

**Learn and Review.** With curated content, Learn offers topics and Most common words. A lesson takes up to five remaining senses. Topic membership determines what appears together. The vocabulary ID determines progress, so a sense learned in one topic counts in others. Basic Learn remains available without curated content. Review serves due cards only. Older clients can still request mixed sessions.

**First schedule.** Study and recognition lead to typed recall and a second typed recall during recap. A reveal gives practice only. Missed prompts return. Each successful recap saves the first FSRS schedule for that sense with the lesson cursor, even if other senses remain. A prior miss gives Hard, otherwise Good. The timed review rules above apply to later reviews.

**Interruptions.** The server saves accepted steps in `lesson_progress`. Resume continues outstanding work. Restart preserves misses and completed schedules. Switching topics or retrying a step must not create a second first review. An unfinished new sense has no due date.

**Spanish pilot.** Learn and Review offer the Arena Spanish layout and system input. [Pilot setup](../../Source-code/Backend/extra_content/TA35.md) and [optional refills](../../Source-code/Backend/extra_content/LEARNING_REFILLS.md) describe separate learning inventories. Neither changes frozen Arena membership.
