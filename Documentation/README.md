# Documentation Index

Docs for this project, organized by **lifecycle**: work flows `Proposal → Implementation → Foundational` (future → present → past, kept because it still matters).

| Folder | Time | Holds |
|---|---|---|
| [`Proposal/`](Proposal/README.md) | future | Documented but not committed to: ideas, feature proposals, open questions, candidate stack/schema decisions. |
| [`Implementation/`](Implementation/README.md) | present | Work in progress, as a staged build ladder. |
| [`Foundational/`](Foundational/README.md) | past, permanent | What the project is, how it is built, why — the locked axioms and settled architecture. |

Start with [`Foundational/project_axioms.md`](Foundational/project_axioms.md) — every decision below is checked against it.

### Spanish pilot

- [Arena ladder](Implementation/Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) and [Stage 3 acceptance](Implementation/arena-stage3-acceptance.md)
- [Stage 4 local evidence and remaining deployment checks](Implementation/arena-stage4-acceptance.md)
- [Seed and teammate import](../Source-code/Backend/extra_content/ARENA_STAGE3.md)
- [Data licence](../DATA_LICENSE.md) and [third-party notices](../THIRD_PARTY_NOTICES.md)


See the root [README](../README.md) for a general project overview.

## Lifecycle rule

1. A new idea, feature, or open question starts in `Proposal/`.
2. When someone commits to building it, `git mv` it into `Implementation/` and break it into stages small enough to ship and revert alone.
3. When the last stage ships, move only the **decisions and why** into `Foundational/` and delete the implementation doc.

Never leave a doc in a folder that no longer describes its truth. Moving a doc is the update.

## No-drift rule

Docs rot silently; this section is the guard. Whoever changes the plan or the code owns the docs for that change.

**With every change** (same commit):

- Changed scope, direction, or a decision → update the doc that describes it.
- Finished or started a stage → update its state in `Implementation/README.md`.
- Moved, renamed, or deleted a doc → fix every pointer to it.
- Added a doc → add it to its folder's `README.md` index.

**Periodically:**

1. Skim `Foundational/` for anything that's quietly stopped being true.
2. Skim `Implementation/` for a ladder that's fully done (graduate it) or stalled (demote it back to `Proposal/`).
3. Skim `Proposal/` for items now built (delete or graduate) or dead (delete).

**Writing rules:**

- One fact, one home. Link instead of repeating.
- State only what is true now. History belongs to `git log`, not to the doc.
- Foundational docs describe what's settled; `Proposal/` and `Implementation/` docs carry "will" or "might" — never the other way around.
- Per [Axiom 1](Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility gets cut, not promoted.
- Per [Axiom 6](Foundational/project_axioms.md), confirm the current baseline is healthy before starting new work on top of it.
