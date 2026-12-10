# Password Reset

**Status:** Proposal (Under Review)
**Location:** `Documentation/Proposal/login/password-reset.md`
**Depends on:** `login-and-sessions.md` §3 (the `sessions` table this flow revokes into).

---

## 1. Job of This Doc

One job: a person who can't log in because they forgot their password gets a working way back in, without that same mechanism becoming a way for someone else to take over their account. Not registration, not email verification (though the token mechanics rhyme with it), not login itself.

## 2. References Checked

| Source | What it answered here |
| :--- | :--- |
| **Plane** (`views/app/password_management.py`) | A complete, working forgot-password/reset implementation, including a real email-enumeration mistake worth explicitly not copying. |

## 3. The Enumeration Question, Again — and a Disagreement With the Reference This Time

Plane's `ForgotPasswordEndpoint` returns `USER_DOES_NOT_EXIST` at `400` when the submitted email has no account, and a success message when it does. This is a well-known anti-pattern specifically for password reset: it lets anyone enumerate every registered email address on the product by submitting them one at a time to the forgot-password form and watching which ones 400. This is a different situation from `registration.md` §3's duplicate-email case — there, the person is asserting ownership of the email; here, the endpoint should not confirm or deny account existence to whoever is asking at all, since there's no assertion of ownership to validate against.

**Departure from Plane, not an adoption: the response is identical regardless of whether the email exists.**

```
POST /api/identity/password-reset/request
  body: { email: string }
  200  → ALWAYS → { message: "if an account exists, check your email" }
```

No `400`, no distinguishing error code, not even a different response time if that's practically achievable (a constant-time path matters less here than at login since this endpoint already does an email send regardless, but the status code and body must not vary).

## 4. Token Model: DB-Backed, for Consistency With `sessions`

Two legitimate options exist. Plane's `PasswordResetTokenGenerator` (Django's built-in) is a **stateless, signed token**: it encodes the user's ID plus a hash derived from their current password hash and a timestamp, so it self-invalidates the moment the password actually changes or a configured window passes — no database row needed at all.

The alternative is a dedicated `password_reset_tokens` table (id, user_id, token_hash, expires_at, used_at), mirroring `login-and-sessions.md` §3's `sessions` table shape.

**Decision: DB-backed table, not the stateless-signed approach**, for one concrete reason the stateless design doesn't give you as cleanly: explicit, auditable single-use (`used_at` set on redemption) and the ability to invalidate *all* outstanding reset tokens for a user in one query if something looks wrong — the same operational shape this proposal already committed to for sessions. Running two different token philosophies (one stateless-signed, one DB-backed) in the same codebase for mechanically similar problems is the kind of inconsistency Axiom 4's scope discipline argues against; one pattern, reused, is simpler to reason about and to audit.

## 5. On Successful Reset: Revoke Every Other Session

Not present in Plane's implementation as examined, and worth adding deliberately: if someone's password needed resetting, the most likely reason is they lost control of it — so a successful reset should invalidate every existing session for that account (`DELETE`/revoke every row in `login-and-sessions.md`'s `sessions` table for that `user_id`), not just leave old sessions (potentially the attacker's) alive alongside the new password. The person doing the reset is already re-authenticating via the email flow; being logged out of other devices is the expected, safe behavior, not a surprise.

## 6. OAuth-Only Accounts

A user whose only credential is a GitHub `oauth_accounts` row (`oauth-providers.md`) has `password_hash = NULL`. If they submit their email to this flow: either (a) silently do nothing but return the same generic §3 response (so this endpoint still can't be used to detect which accounts are OAuth-only), and separately surface "use Sign in with GitHub" only *after* they've proven mailbox ownership some other way, or (b) let the reset flow set a password for the first time, which effectively adds email/password as a second credential on an existing GitHub-linked account. **(b) is more useful and isn't a security regression** given `oauth-providers.md` §6 already treats email as the account's join key — but it's a product decision, flagged rather than assumed, in §8 below.

## 7. Wire Contract

```
POST /api/identity/password-reset/request    [rate-limited, per login-and-sessions.md §6]
  body: { email: string }
  200  → ALWAYS, regardless of account existence (§3)

POST /api/identity/password-reset/confirm     [rate-limited]
  body: { token: string, new_password: string }
  200  → validates token against password_reset_tokens (unused, unexpired, §4);
         sets users.password_hash; marks token used_at;
         revokes all sessions for user_id (§5)
  400  → { error: "invalid_or_expired_token" }
  400  → { error: "password_too_weak" }        # same zxcvbn check as registration.md §4
```

**Implementation note (interim, anticipated — this slice is Stage 5, not yet built; `Documentation/Implementation/Identity & Auth — Initial Implementation on fastapi-users.md` §7):** when built on `fastapi-users`, `get_reset_password_router()`'s own source (verified directly) already diverges from this contract the same way email verification's sibling flow did: `/forgot-password` returns `202`, not this doc's `200`, and `/reset-password` errors come back as `{detail: "RESET_PASSWORD_BAD_TOKEN"}` / `{detail: {code: "RESET_PASSWORD_INVALID_PASSWORD", reason: "..."}}`, not `{error: "invalid_or_expired_token"}` / `{error: "password_too_weak"}`. Noted ahead of Stage 5 so this isn't discovered per-feature later (Axiom 6) — same `detail`-vs-`error` gap as every other endpoint in this folder, tracked once, centrally, in the Implementation doc.

## 8. Open Items

1. **Confirm the password-strength check reuses `registration.md` §4's `zxcvbn` threshold** rather than a separate policy — one password-strength rule, not two.
2. **Decide §6's OAuth-only-account behavior** — (a) vs. (b) — before this slice ships; either is defensible, but it needs an explicit choice.
3. Per Axiom 6/5: confirm baselines pass before this slice starts; any new test needs explicit sign-off first.
