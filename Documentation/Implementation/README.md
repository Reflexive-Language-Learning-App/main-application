# Implementation

Work **in progress**, as a staged build ladder. This is the **present**.

Each doc here is one ladder: a table of stages, each `done`, `current`, `next`, `queued`, or `blocked`. Exactly one stage per ladder is `current`.

| Ladder | Status | Current stage |
|---|---|---|
| [Identity & Auth — fastapi-users](Identity%20%26%20Auth%20%E2%80%94%20Initial%20Implementation%20on%20fastapi-users.md) | stage 4 done tests will be added soon | stage 4 done (stage 5 is `next`) |
| [Reflex Arena — Spanish pilot](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) | stages 1–2 specified (client-only), no code yet | stage 1 `current` (stage 2 is `next`) |

**Rules for this folder**

- Entry: a [`../Proposal/`](../Proposal/README.md) item is promoted here when someone commits to building it. Move it (`git mv`), then break it into stages, each small enough to ship and revert alone.
- Per [Axiom 6](../Foundational/project_axioms.md), confirm the existing baseline is healthy before adding a new stage — never build on top of an unverified or broken one.
- Per [Axiom 4](../Foundational/project_axioms.md), finish and test one stage before starting the next; don't let a ladder's scope creep mid-build.
- Keep done stages to one line. The code and `git log` are the detail.
- Exit: when the last stage ships, move the decisions and why into [`../Foundational/`](../Foundational/README.md) and delete the ladder.
- Update a stage's state in the same commit that changes the code.
