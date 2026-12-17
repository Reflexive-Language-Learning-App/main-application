# Implementation

Work **in progress**, as a staged build ladder. This is the **present**.

Each doc here is one ladder: a table of stages, each `done`, `current`, `next`, `queued`, or `blocked`. Exactly one stage per ladder is `current`.

| Ladder | Status | Current stage |
|---|---|---|
| [Reflex Arena — Spanish pilot](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) | stages 1–4 specified (Stages 1–2 client-only), no code yet | stage 1 `current` (stage 2 is `next`) |
| [Track A — Core loop](Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md) | stages TA-1 and TA-2 specified, no code yet | TA-1 `current` (TA-2 is `blocked` on Reflex Arena stage 3) |
| [`out-of-scope-for-v1/`](out-of-scope-for-v1/README.md) | directory — stages 1–6 of Identity & Auth shipped and retired to `Foundational/design-notes.md`; what's left (rate limiting, guest mode, GitHub OAuth) lives here, not started | see directory |

**Rules for this folder**

- Entry: a [`../Proposal/`](../Proposal/README.md) item is promoted here when someone commits to building it. Move it (`git mv`), then break it into stages, each small enough to ship and revert alone.
- Per [Axiom 6](../Foundational/project_axioms.md), confirm the existing baseline is healthy before adding a new stage — never build on top of an unverified or broken one.
- Per [Axiom 4](../Foundational/project_axioms.md), finish and test one stage before starting the next; don't let a ladder's scope creep mid-build.
- Keep done stages to one line. The code and `git log` are the detail.
- Exit: when the last stage ships, move the decisions and why into [`../Foundational/`](../Foundational/README.md) and delete the ladder.
- Update a stage's state in the same commit that changes the code.
