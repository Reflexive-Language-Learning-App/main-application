# Out of Scope for V1

Proposal-stage items explicitly **not** part of the V1 milestone they once sat alongside — split out once the rest of that milestone shipped and retired, so what's still open doesn't masquerade as part of a finished slice. This is still `Proposal/`: nothing here is promised or being worked on.

| Doc | Kind | Holds |
|---|---|---|
| [`login/`](login/README.md) | Feature proposal (directory) | `Identity` module account handling still open: GitHub-now/Google-Apple-later OAuth (`oauth-providers.md`) and guest→account conversion (`guest-account-migration.md`). Login/sessions, registration, email verification, and password reset — the rest of this folder's original six docs — shipped as the Dec 10 milestone and were retired to [`../../Foundational/design-notes.md`](../../Foundational/design-notes.md); see [`login/README.md`](login/README.md) for the full split. |

**Rules for this folder**

Same rules as [`../README.md`](../README.md) — this is a subdirectory of `Proposal/`, not a different lifecycle stage. A doc moves back to the top of `Proposal/` if its deferral is reconsidered before V1 ships, and promotes to `../../Implementation/` the normal way once a developer commits to building it.
