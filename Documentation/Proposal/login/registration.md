# Registration

**Status:** Proposal (Under Review)
**Location:** `Documentation/Proposal/login/registration.md`
**Depends on:** `login-and-sessions.md` (session issued identically on successful registration), `oauth-providers.md` (a GitHub signup is a registration, routed through the OAuth callback, not this endpoint).

---

## 1. Job of This Doc

One job: what happens when someone submits a new email + password to create an account. Nothing about logging back in, resetting a forgotten password, or verifying the email belongs to them — those are separate docs in this folder.

## 2. References Checked

| Source | What it answered here |
| :--- | :--- |
| **Plane** (`adapter/base.py::complete_login_or_signup`, `provider/credentials/email.py`) | Duplicate-email handling, password-strength checking at signup time, and the shared code path that also serves OAuth signup. |

## 3. Duplicate Email: Reject, and Say So

Plane's `EmailProvider.set_user_data()` raises `USER_ALREADY_EXIST` with a 400 if the email is already registered at signup time — the opposite of `login-and-sessions.md` §5's "stay generic" rule for login failures.

**This is not a contradiction; the threat models differ.** At login, a generic error prevents an attacker from using the login form to probe which emails are registered. At registration, the person submitting the form is asserting *this is my email* — telling them it's already taken doesn't leak anything to a third party, it tells the account owner (or someone squatting on their address) something they'd otherwise have no way to find out except by trying to log in, where §5's generic error already protects them. **Adopted: `USER_ALREADY_EXIST` is a normal, specific, user-facing error at registration.**

The practical UI consequence: the registration form's error state should nudge toward `/login` or `password-reset.md`'s forgot-password flow rather than just rejecting silently — a person who forgot they already have an account needs a way out, not a dead end.

## 4. Password Strength: Score-Based, Not Rule-Based

Plane uses `zxcvbn` (score ≥ 3 out of 4) rather than a fixed rule set ("8+ characters, 1 uppercase, 1 digit, 1 symbol"). `zxcvbn` estimates actual crack-resistance against common patterns, dictionary words, and keyboard walks — a rule-based policy accepts `Passw0rd!` (satisfies every rule, cracks in seconds) and can reject a long, genuinely strong passphrase that happens to use no digits.

**Adopted.** Backend: `zxcvbn` (or an equivalent score-based library in the Python ecosystem — `zxcvbn-python` exists) scoring the submitted password before it's hashed and stored; reject below the threshold with a specific, actionable error (`PASSWORD_TOO_WEAK`), not a vague "invalid password."

## 5. Shared Code Path With OAuth Signup

Plane's `complete_login_or_signup()` is the single function every provider — email/password, magic code, or any OAuth provider — calls to decide new-user-vs-existing-user and create the `users` row. This is the mechanism that makes `oauth-providers.md` §6's account linking work: a registration isn't special-cased logic duplicated per entry point, it's one code path reached from multiple adapters.

**Adopted as the shape, not duplicated here.** `modules/identity/registration/` (this slice) and `modules/identity/oauth/base.py` (`oauth-providers.md` §4) both call the same shared `create_or_link_user()` helper rather than each independently inserting into `users`.

## 6. Guest-Initiated Registration Is Not This Flow

A guest (per `guest-account-migration.md`) who decides to create a real account is **not** hitting this endpoint fresh — they already have a `users` row (created anonymously), and "registering" for them means attaching a password to that existing row, not creating a new one. This doc's wire contract below is for a visitor with no prior session at all. See `guest-account-migration.md` §4 for the guest case; conflating the two would mean a guest's sprint history silently gets orphaned on a brand-new row.

## 7. Wire Contract

```
POST /api/identity/register                [rate-limited, per login-and-sessions.md §6]
  body: { email: string, password: string }
  200  → creates `users` row (via the shared create_or_link_user() path, §5);
         issues a session identical to a successful login (see login-and-sessions.md §9);
         triggers email-verification.md's initial verification email
  400  → { error: "user_already_exists" }       # §3 — specific, on purpose
  400  → { error: "password_too_weak" }          # §4
  400  → { error: "invalid_email" }
  429  → { error: "rate_limit_exceeded" }
```

**Implementation note (interim, as built — `Documentation/Implementation/Identity & Auth — Initial Implementation on fastapi-users.md` §5/§7/§9):** two things in this contract don't hold under the `fastapi-users` interim build. First, register does **not** issue a session — `fastapi_users.router.register`'s own route (verified directly in its source) only creates the account and returns `201` with the user object; the frontend has to make a separate, explicit `POST /login` afterward, not the one request this doc's `200` line implies. Second, errors come back as `{detail: "REGISTER_USER_ALREADY_EXISTS"}` and `{detail: {code: "REGISTER_INVALID_PASSWORD", reason: "..."}}`, not `{error: "user_already_exists"}` / `{error: "password_too_weak"}`; `invalid_email` isn't a custom `400` at all — a malformed email fails Pydantic's own field validation as a `422`, before the route body ever runs. Both are reported as open, not silently decided: whether to add an `on_after_register` hook that logs the caller in (one request, matching this doc) or keep the two-step flow is still a live call (see Open Items below); the error-shape gap is shared with every other endpoint in this folder and tracked once, centrally, in the Implementation doc rather than per-doc.

## 8. Open Items

1. **Confirm `zxcvbn` (or equivalent) is an acceptable new Python dependency** — not yet listed in `tech_stack.md`.
2. **Decide whether registration requires email verification before first use**, or allows a grace period — resolved in `email-verification.md`, not here; this endpoint only triggers that flow, it doesn't define its rules.
3. Per Axiom 6/5: confirm baselines pass before this slice starts; any new test needs explicit sign-off first.
4. **Decide whether register should auto-login** (see the Implementation note above) — add the hook so this doc's one-request flow is accurate, or update this doc's wire contract to the shipped two-request flow instead. Currently neither; the gap is only flagged.
