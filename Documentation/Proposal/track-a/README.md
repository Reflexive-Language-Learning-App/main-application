# Track A (Immersion)

Proposal-stage docs for Track A — the untimed, user-driven learning half of the product. This is the **future**: nothing here is promised or built. `Immersion` exists today only as an empty routing stub (`Source-code/Backend/app/modules/immersion/routes.py`).

> **Superseded:** the current, self-contained Track A proposal is [`../track-a-v1-approach/`](../track-a-v1-approach/README.md). This folder is kept for reference and may be removed after review.

| Doc | Kind | Holds |
| :--- | :--- | :--- |
| [`track_a_initial_proposal.md`](track_a_initial_proposal.md) | Discovery proposal (incremental draft) | What Track A is for and who it is for, scope/team/timeline constraints, honest emotional register, and hard constraints (desktop-only hard block, no mid-exercise resume, no loss-framing, accessibility out of V1). Layers 0–4 of a 6-layer discovery conversation are settled; Layers 5–6 and Q39 are still open. |
| [`track_a_functional_oriented_design.md`](track_a_functional_oriented_design.md) | Design proposal (analysis) | Function-oriented analysis of A1–A8: context and Level 1 data-flow diagrams, functional decomposition, structure charts, data dictionary, and the six data flows across the `Immersion` ↔ `ReflexArena` boundary. Built from this folder's proposal, [`../reflex_arena.md`](../reflex_arena.md) (Track B, with its V1/Later labels), Track B's [build ladder](../../Implementation/Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) and [`../../Foundational/initial Idea.md`](../../Foundational/initial%20Idea.md). Finds that no flow is live in Track B's V1; lists ten open questions (O1–O10) for the developers and the Track B collaborator. |
| [`implementation_proposal.md`](implementation_proposal.md) | V1-wide plan | The V1 plan across Tracks A, B and C: scope at a glance, what changed since the origin draft, intentional cuts, the data model, the module map, and the staged ladder (TA-1 to TA-8 with Track B and C) with gating decisions. Moved here from `Proposal/`. |

Reading order: the initial proposal first (constraints), then the design doc (structure), then [`implementation_proposal.md`](implementation_proposal.md) §7 for the Track A stage ladder (TA-1 to TA-8) ordered against Track B's stages. The design doc's open items O1–O10 are the decisions that gate those stages; O3, O8 and O9 are the ones needed first.

**Rules for this folder**

- Same rules as [`../README.md`](../README.md): this is a subdirectory of `Proposal/`, not a different lifecycle stage. Nothing here is built; claims about "today" must still be true.
- Promote a doc to [`../../Implementation/`](../../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Per [Axiom 4](../../Foundational/project_axioms.md), finish and test one stage before starting the next; per [Axiom 6](../../Foundational/project_axioms.md), confirm the baseline is healthy before building on it.
- A new Track A doc gets a row in the table above in the same commit.
