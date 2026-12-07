# Login / Account Handling Proposals

Account handling, split into one file per job rather than one proposal doc covering all of it — each file is small enough to read, revise, and (per the repo's lifecycle rule) eventually promote or delete on its own.

| Doc | Job | Depends on |
|---|---|---|
| [`login-and-sessions.md`](login-and-sessions.md) | Email/password login, logout, and the session model (server-side, revocable — not a stateless JWT) everything else in this folder sits on top of. | — |
| [`oauth-providers.md`](oauth-providers.md) | The `users`/`oauth_accounts` schema and provider-adapter shape that let GitHub ship now and Google/Apple be added later without a migration. | `login-and-sessions.md` |
| [`registration.md`](registration.md) | New email/password account creation: duplicate-email handling, password-strength policy. | `login-and-sessions.md`, `oauth-providers.md` |
| [`email-verification.md`](email-verification.md) | Proving mailbox ownership for email/password accounts (OAuth accounts skip this — the provider already verified it). | `registration.md` |
| [`password-reset.md`](password-reset.md) | Forgot-password flow, token model, and revoking other sessions on reset. | `login-and-sessions.md` |
| [`guest-account-migration.md`](guest-account-migration.md) | What a guest session is, and what "converting" to a real account does to data that already exists under it. | `login-and-sessions.md`, `registration.md`, `oauth-providers.md` |

## Why a directory instead of one doc

The original draft of this work was a single `login_page.md` covering login, logout, and OAuth together. Pulling in registration, email verification, password reset, and guest conversion into that same file would have meant one doc doing six jobs — exactly what Axiom 4's scope discipline argues against. Splitting here means a reviewer can approve `registration.md` without having opinions forced on them about the guest-conversion collision case in `guest-account-migration.md` §5, which is a materially harder, still-unresolved product question.

## Sources examined

Four open-source codebases were cloned and read (not just documentation) to ground every decision above in a working implementation rather than received wisdom. Each doc above states exactly which of these it drew from and where it deliberately disagreed with one:

- **Directus** (`directus/directus`) — same frontend stack (Vue 3 Composition API + Pinia + Vue Router).
- **`fastapi-users`** (`fastapi-users/fastapi-users`) — same backend framework + ORM (FastAPI, SQLAlchemy 2.0 async) as `tech_stack.md`.
- **Plane** (`makeplane/plane`) — a production OSS SaaS already shipping our exact target provider set (email/password + GitHub + Google) on one codebase.
- **Supabase Auth / GoTrue** (`supabase/auth`) — the engine family behind `tech_stack.md`'s own "Neon Auth," and the only one of the four with a real anonymous/guest-user concept.

## Still open across this whole folder

The single hardest unresolved question in this set is `guest-account-migration.md` §5 (what happens when a guest with real progress collides on email with an existing account) — none of the four references above have an answer, because none of them have a guest that accumulates meaningful progress before converting. Every other open item is listed per-doc, in that doc's own "Open Items" section, not duplicated here.

## Rules for this folder

Same rules as [`../README.md`](../README.md) — this is a subdirectory of `Proposal/`, not a different lifecycle stage. Nothing here is promised or built; promotion to `../../Implementation/` happens per-doc (not as a whole-folder move) once a developer commits to building that specific slice, at which point that one file moves and gets broken into stages.
