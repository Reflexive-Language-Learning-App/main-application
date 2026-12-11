# Login / Account Handling Proposals

Account handling, split into one file per job rather than one proposal doc covering all of it — each file is small enough to read, revise, and (per the repo's lifecycle rule) eventually promote or delete on its own.

Four of the original six docs here — `login-and-sessions.md`, `registration.md`, `email-verification.md`, `password-reset.md` — shipped as the Dec 10 "Login & Account Handling (Email)" milestone and were retired per the lifecycle rule: their decisions and why now live in [`../../../Foundational/design-notes.md`](../../../Foundational/design-notes.md#identity--auth-v1-emailpassword-sessions-verification-reset-account-lifecycle), and the compromises made to ship them in [`../../../Foundational/out-of-scope-for-v1/identity-auth.md`](../../../Foundational/out-of-scope-for-v1/identity-auth.md). Their discovery material (reference-codebase notes, wire-contract drafts, open-item history) lives in git history, not here.

| Doc | Job | Depends on |
|---|---|---|
| [`oauth-providers.md`](oauth-providers.md) | The `users`/`oauth_accounts` schema and provider-adapter shape that let GitHub ship now and Google/Apple be added later without a migration. Schema shipped already (free, from `fastapi-users`); the OAuth routes themselves have not. | [`../../../Foundational/design-notes.md`](../../../Foundational/design-notes.md) (session issuance) |
| [`guest-account-migration.md`](guest-account-migration.md) | What a guest session is, and what "converting" to a real account does to data that already exists under it. The `is_guest` column shipped already; the guest-session and conversion routes have not. | [`../../../Foundational/design-notes.md`](../../../Foundational/design-notes.md) (route guard, session issuance), `oauth-providers.md` §6 (account-linking-by-email applies here too) |

## Why a directory instead of one doc

The original draft of this work was a single `login_page.md` covering login, logout, and OAuth together. Pulling in registration, email verification, password reset, and guest conversion into that same file would have meant one doc doing six jobs — exactly what Axiom 4's scope discipline argues against. Splitting here is also why the four shipped docs above could retire independently once their slice landed, without the two still-open docs needing to be touched.

## Sources examined

Historical record for the whole folder, including the four now-retired docs (their full source-by-decision mapping lived in each doc; see git history). Four open-source codebases were cloned and read (not just documentation) to ground every decision in a working implementation rather than received wisdom:

- **Directus** (`directus/directus`) — same frontend stack (Vue 3 Composition API + Pinia + Vue Router). Informed the now-retired `login-and-sessions.md`.
- **`fastapi-users`** (`fastapi-users/fastapi-users`) — same backend framework + ORM (FastAPI, SQLAlchemy 2.0 async) as `tech_stack.md`. Still the live source for `oauth-providers.md`'s schema.
- **Plane** (`makeplane/plane`) — a production OSS SaaS already shipping our exact target provider set (email/password + GitHub + Google) on one codebase.
- **Supabase Auth / GoTrue** (`supabase/auth`) — the engine family behind `tech_stack.md`'s original "Neon Auth" choice (since dropped — see `Foundational/design-notes.md`), and the only one of the four with a real anonymous/guest-user concept, still the live source for `guest-account-migration.md`.

## Still open across this whole folder

The single hardest unresolved question in this set is `guest-account-migration.md` §5 (what happens when a guest with real progress collides on email with an existing account) — none of the four references above have an answer, because none of them have a guest that accumulates meaningful progress before converting. Every other open item is listed per-doc, in that doc's own "Open Items" section, not duplicated here.

## Rules for this folder

Same rules as [`../README.md`](../README.md) — this is a subdirectory of `Proposal/out-of-scope-for-v1/`, itself a subdirectory of `Proposal/`, not a different lifecycle stage. Nothing here is promised or built; promotion to `../../../Implementation/` happens per-doc (not as a whole-folder move) once a developer commits to building that specific slice, at which point that one file moves and gets broken into stages.
