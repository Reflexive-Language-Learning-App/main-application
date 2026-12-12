# Track A (Immersion)

Proposal-stage docs for Track A — the untimed, user-driven learning half of the product. This is the **future**: nothing here is promised or built. `Immersion` exists today only as an empty routing stub (`Source-code/Backend/app/modules/immersion/routes.py`).

| Doc | Kind | Holds |
| :--- | :--- | :--- |
| [`track_a_initial_proposal.md`](track_a_initial_proposal.md) | Discovery proposal (incremental draft) | What Track A is for and who it is for, scope/team/timeline constraints, honest emotional register, and hard constraints (desktop-only hard block, no mid-exercise resume, no loss-framing, accessibility out of V1). Layers 0–4 of a 6-layer discovery conversation are settled; Layers 5–6 and Q39 are still open. |
| [`track_a_functional_oriented_design.md`](track_a_functional_oriented_design.md) | Design proposal (analysis) | Function-oriented analysis of A1–A8: context and Level 1 data-flow diagrams, functional decomposition, structure charts, data dictionary, and the six data flows that cross the `Immersion` ↔ `ReflexArena` boundary, built from this folder's proposal, [`../reflex_arena.md`](../reflex_arena.md) (Track B) and [`../../Foundational/initial Idea.md`](../../Foundational/initial%20Idea.md). Lists eight open questions for the Track B collaborator. |

Reading order: the initial proposal first (constraints), then the design doc (structure). The design doc's open items O1–O8 are the ones that need collaborator sign-off before the Track A ↔ Track B contract can be frozen.

**Rules for this folder**

- Same rules as [`../README.md`](../README.md): this is a subdirectory of `Proposal/`, not a different lifecycle stage. Nothing here is built; claims about "today" must still be true.
- Promote a doc to [`../../Implementation/`](../../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Per [Axiom 4](../../Foundational/project_axioms.md), finish and test one stage before starting the next; per [Axiom 6](../../Foundational/project_axioms.md), confirm the baseline is healthy before building on it.
- A new Track A doc gets a row in the table above in the same commit.
