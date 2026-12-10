# Email Verification

**Status:** Proposal (Under Review)
**Location:** `Documentation/Proposal/login/email-verification.md`
**Depends on:** `registration.md` (triggers the initial verification send), `oauth-providers.md` §5 (GitHub's verified-primary-email check substitutes for this flow entirely).

---

## 1. Job of This Doc

One job: proving the person registering with email/password actually controls that mailbox, and what's gated behind that proof. Not registration itself, not password reset (which has its own token flow in `password-reset.md`, even though the mechanics rhyme).

## 2. References Checked

| Source | What it answered here |
| :--- | :--- |
| **Plane** (`provider/credentials/magic_code.py`) | A concrete, race-safe, rate-limited numeric-code verification mechanism — the closest working analog to an email-verification code in any of the references examined. |
| **Oauth-providers.md's own finding** (GitHub, §5) | OAuth logins don't need this flow at all — the provider already proved the email. |

## 3. OAuth Accounts Skip This Flow Entirely

This is worth stating as the first decision, since it's easy to over-build: per `oauth-providers.md` §5, a GitHub login already required a verified-primary email from GitHub itself before the account was created or linked. Re-verifying it here would be redundant and would gate a GitHub user behind an email they may not even check regularly. **Only accounts created via `registration.md`'s email/password path go through this flow.**

## 4. Verification Mechanism: Reuse the Magic-Code Pattern, Don't Invent a New One

Plane's `MagicCodeProvider` is built for passwordless sign-in, but its mechanics are exactly what an email-verification code needs, and they handle a class of bug that's easy to get wrong on a first pass:

- **Two independent rate limits, not one.** An *issuance* cap (`MAX_CODES_PER_WINDOW = 4` per 10-minute window) separate from a *verification-attempt* cap (`MAX_VERIFY_ATTEMPTS = 5` per issued code). Without the first, someone can trigger unlimited emails by repeatedly requesting a new code; without the second, someone can brute-force an 8-digit code within its TTL.
- **Atomic counters under concurrency.** Both caps are incremented via a Redis `INCR` + first-time `EXPIRE` Lua script, not a read-modify-write — a plain JSON counter would race under parallel requests and let the cap be exceeded.
- **Single-use.** The code and its counters are deleted from the store on successful verification, so a verified code can't be replayed.

**Adopted as the mechanism**, scoped down for our case: the code's only job is "yes, this mailbox received it," not sign-in itself, so it doesn't need the full `set_user_data()` round-trip Plane wires it into — just confirm the code, set `users.email_verified_at = now()`.

## 5. What's Gated Behind Verification: a Product Decision, Not a Technical One

Two real options, and they have different consequences:

| Option | Consequence |
| :--- | :--- |
| **Hard gate** — unverified accounts can't log in at all | Simple to reason about, but a person who mistypes their email or whose provider delays delivery is locked out of an account they just created, with no recourse except re-registering (which `registration.md` §3 already rejects as a duplicate). |
| **Soft gate** — full login allowed, but specific actions require verification | Matches this product's own existing design: per `initial Idea.md` (C2) and `reflex_arena.md`, Ranked leaderboard submission already has integrity requirements (anti-cheat, server-recomputed scores). Gating **ranked leaderboard submission** specifically behind `email_verified_at IS NOT NULL` is a natural extension of integrity controls that already exist, without blocking a new user from trying the Reflex Arena or Track A immediately after signing up. |

**Recommendation: soft gate, scoped to ranked leaderboard submission.** This is stated as a recommendation, not a locked decision, because it's a product call outside this doc's technical scope — flagged explicitly in §7 below rather than decided unilaterally here.

## 6. Wire Contract

```
POST /api/identity/verify-email/send        [rate-limited: issuance cap, §4]
  (authenticated; no body)
  200  → { message: "check your email" }     # sent regardless of current verification state,
                                              # idempotent if already verified
  429  → { error: "rate_limit_exceeded" }

POST /api/identity/verify-email/confirm      [rate-limited: verify-attempt cap, §4]
  body: { code: string }
  200  → sets users.email_verified_at = now(); code invalidated (single-use)
  400  → { error: "invalid_code" } | { error: "expired_code" }
```

**Implementation note (interim, as built — `Documentation/Implementation/Identity & Auth — Initial Implementation on fastapi-users.md` §7, full detail there):** this slice (Stage 4) adopted the library's stateless-JWT mechanism (§4 above, "accept default") rather than the magic-code pattern, and the wire contract above doesn't survive that choice unchanged: `send` is `202`, unauthenticated, with `email` required in the body (not this doc's authenticated/no-body `200`); `confirm` takes `token`, not `code`, succeeds with the full user object, and fails with `{detail: "VERIFY_USER_BAD_TOKEN"}` or `{detail: "VERIFY_USER_ALREADY_VERIFIED"}` — no invalid-vs-expired distinction, and a third case (`VERIFY_USER_ALREADY_VERIFIED`) this doc didn't anticipate. Also unresolved, still: §4's rate limits (issuance cap, verify-attempt cap) are **not built** — both routes ship with no rate limiting at all (deferred to Stage 7), so the `[rate-limited: ...]` annotations above are aspirational, not current.

## 7. Open Items

1. **Decide hard vs. soft gate (§5)** — explicitly a product/developer decision, not resolved by this doc. Recommendation given, not assumed.
2. **If soft-gated:** confirm which specific actions require `email_verified_at` beyond ranked leaderboard submission (e.g., public deck sharing per `initial Idea.md` C3?) before `Implementation/` work starts, so it isn't discovered per-feature later (Axiom 6).
3. **Redis dependency**: `tech_stack.md` doesn't currently list Redis anywhere else in the V1 stack. Confirm whether this mechanism's rate-limit counters justify adding it, or whether an equivalent can run against Postgres (e.g. a counter table with a short TTL via a cron sweep) for a $0-tier deployment that doesn't want a second datastore.
