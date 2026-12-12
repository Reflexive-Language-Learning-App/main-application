# Guest Mode & Converting a Guest to a Real Account

**Status:** Proposal (Under Review)
**Location:** `Documentation/Proposal/out-of-scope-for-v1/login/guest-account-migration.md`
**Related Docs:** `Documentation/Foundational/initial Idea.md` (C1 — Guest/Try-First Mode)
**Depends on:** `Documentation/Foundational/design-notes.md` (route guard, session issuance, and the registration/duplicate-email behavior that establishes guest conversion is *not* fresh registration — `login-and-sessions.md` and `registration.md` both shipped and were retired there), `oauth-providers.md` §6 (account-linking-by-email applies here too).

**Status note (2026-12-11):** the `is_guest` column has already shipped (it came free alongside the OAuth schema in Stage 1, to avoid a later migration) — see `Foundational/design-notes.md`. The guest-session route, the conversion routes, and this doc's §5 collision handling have not; see `Documentation/Implementation/out-of-scope-for-v1/Identity & Auth — Remaining Work (Rate Limiting, Guest Mode, GitHub OAuth).md` (Stage 8, and open decision #2) for the active ladder.

---

## 1. Job of This Doc

One job: what a guest session actually is, and what happens to it when that person decides to create a real account. None of the other references examined for this project have a guest/anonymous concept — Directus, `fastapi-users`, and Plane all assume everything behind the login wall is private by default. This is the one slice in this folder where a fourth, different reference mattered more than the first three.

## 2. Reference Checked

| Source | What it answered here |
| :--- | :--- |
| **Supabase Auth / GoTrue** (`internal/api/anonymous.go`, `internal/models/identity.go`) | The only one of the four references examined across this entire proposal effort that has a real, shipped anonymous-user concept — and its architecture is different from (and better than) the "local-only data, merge on signup" model this doc started from. |

## 3. The Key Architectural Decision: a Guest Is a Real `users` Row From the Start

The instinctive design — track guest progress in `localStorage`/IndexedDB, and "migrate" it into a server-side account only once the person registers — creates a migration/merge problem by construction: two different storage mechanisms for the same data, a client-side format that has to be translated server-side, and a window where a guest's progress can be lost (cleared browsing data, different device) with no recovery, which directly contradicts this product's Axiom 1 commitment to genuine learning-utility continuity.

GoTrue's `SignupAnonymously` handler does something structurally different: it calls **the exact same `signupNewUser()` function** used for a real signup, just with `params.Provider = AnonymousProvider` and no email, then issues a session through the identical `issueRefreshToken()` path any other login uses. The anonymous user is a first-class row in the same `users` table from the first request — distinguished by a flag (GoTrue uses an `is_anonymous` JWT claim), not by living in a different system.

**Adopted as the core decision: a guest session creates a real `users` row immediately** (`users.is_guest = true`, no email, no password), and every table a logged-in user's data lives in (`sprint_runs`, `user_word_progress`) is written against that same `user_id` from the guest's very first Reflex Sprint. There is no separate guest data store and therefore no merge format to design.

## 4. Converting: Attaching a Credential, Not Migrating Data

Because of §3, "converting" a guest to a permanent account is not a data operation at all — it's attaching a credential to a row that already exists and already has data attached to it. GoTrue's `linkIdentity()` does exactly this: it calls `updateUser()` on the *same* user ID to add an email/password or OAuth identity, and nothing about the user's existing data moves, because nothing was ever in a separate place.

Concretely, for this product: a guest who chooses to register with email/password calls `registration.md`'s flow with one difference from a fresh signup — the server already has a `user_id` (from the guest's session cookie) and sets `email`/`password_hash`/`is_guest = false` on *that* row rather than creating a new one. A guest who chooses "Sign in with GitHub" goes through `oauth-providers.md`'s flow the same way: the `oauth_accounts` row is created with `user_id` pointing at the existing guest row.

## 5. The Collision Case GoTrue's Own Docs Flag as Unsolved — and That Applies to Us Too

GoTrue's documentation is explicit that converting a guest to a *new* account and linking a guest to an *existing* account are different operations, and the second one requires "handling the conflicts yourself" — there's no built-in resolution. The collision: a guest with real local progress (sprint history, FSRS state) tries to register with an email that turns out to already belong to a real account (e.g., they'd signed up on another device earlier and forgot). `oauth-providers.md` §6's account-linking-by-email logic was designed for the simple case — an *empty* new OAuth identity attaching to an existing account — not for a guest row that already has its own populated `sprint_runs` and `user_word_progress` competing with the existing account's history.

**This proposal does not resolve that collision — it names it as a real, Axiom-1-relevant product decision that none of the four references examined gives a ready answer for**, because none of them have a guest that accumulates meaningful progress before converting. The options, stated so this isn't rediscovered mid-implementation:

- **Reject the collision**: tell the guest this email is already registered, direct them to log into the existing account (losing the guest session's progress unless they separately choose to merge it).
- **Prompt for a merge decision**: show the guest their two histories (existing account vs. guest session) and let them choose per-language or overall which to keep — most correct, most UI/engineering cost.
- **Always keep the existing account, discard the guest's**: simplest, but silently throws away real work a learner did, which is a direct Axiom 1 violation if it happens without the person's explicit consent.

## 6. What Guest Mode Actually Gates

Per `initial Idea.md` (C1): guests can run Reflex Sprints and explore the Script Primer unauthenticated. They cannot submit to ranked leaderboards (already an integrity requirement per `reflex_arena.md`, independent of this doc) and, per this proposal's own `is_guest` flag, should not be able to do anything that assumes a durable identity beyond the current browser session — e.g., no email digests (`tech_stack.md` §2.1), since there's no email yet.

This is the third guard state `login-and-sessions.md` §8's route guard needs, beyond simple `public`/`private`: a route can be `guestAllowed: true` (works for both `is_guest` and real users) without being fully `public` (which would also allow a request with no session cookie at all — a guest still needs *a* session, just not a verified one).

## 7. Wire Contract

```
POST /api/identity/guest-session
  (no auth required)
  200  → creates `users` row with is_guest = true, no email/password (§3);
         issues a session identical to a normal login (see login-and-sessions.md §9)

POST /api/identity/convert/password
  (guest session required)
  body: { email: string, password: string }
  200  → sets email/password_hash on the existing guest row, is_guest = false (§4)
  409  → { error: "email_collision" } — see §5; exact handling is an open item, not yet decided

GET  /api/identity/convert/github/authorize
GET  /api/identity/convert/github/callback?code&state
  (guest session required; otherwise identical to oauth-providers.md §8's flow)
  200  → attaches oauth_accounts row to the existing guest row's user_id (§4)
  409  → { error: "email_collision" } — same open item as above
```

**Implementation note (interim, anticipated — this slice is Stage 8, not yet built; see `Documentation/Implementation/out-of-scope-for-v1/Identity & Auth — Remaining Work (Rate Limiting, Guest Mode, GitHub OAuth).md`):** unlike every other doc in this folder, this one doesn't inherit the `{detail: "..."}` gap — `guest-session` and `convert/*` are custom routes against `BaseUserManager`'s own methods, not a `fastapi_users.get_*_router()` call with its own fixed error codes, so there's no library default to diverge from. This doc's `{error: "email_collision"}` shape (once §5's actual collision handling is decided) can be implemented exactly as specified.

## 8. Open Items

1. **Resolve the collision case in §5** before `Implementation/` work starts on this slice — this is the single biggest unresolved question in this entire `login/` folder, and it's a product decision about what a learner is owed when their guest progress conflicts with an existing account, not an engineering detail.
2. **Define `guestAllowed` in the route-guard table** (§6) concretely, route by route, before the first Reflex Arena route is built — flagged here, decided in `login-and-sessions.md` or wherever the route table itself lives.
3. **Guest session expiry/cleanup policy**: an abandoned `is_guest = true` row with no credential ever attached accumulates forever otherwise. Needs a retention decision (e.g., a scheduled job deleting guest rows with no activity past N days) — not addressed by any of the four references, since none of them expose guest data durably enough for this to be their problem.
