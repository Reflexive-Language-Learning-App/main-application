# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`reflex_arena.md`](reflex_arena.md) | Feature proposal | Track B (Reflex Arena) target design with explicit **V1 vs. Later** scope: `grapheme_count` vs. `effort_units`, context disambiguation and lemma-based pool, Net Score + accuracy + proportional skip penalty, balanced batches, the `/start` → `/begin` → `/submit` wire contract and anti-cheat checks, per-language leaderboards, Spanish dead-key input and the on-screen keyboard, modalities and modes (Text now; Image, Audio, Script Drill, Zen/Gauntlet later), accepted limitations, the Track A interlocks, and a decision register of settled / proposed / open questions. Stages 1–4 are specified in the [Reflex Arena ladder](../Implementation/README.md). |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (hosting cold-starts, cross-origin auth, Neon pooling, job idempotency, word-ID stability, GenAI QC, observability, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |
| [`out-of-scope-for-v1/`](out-of-scope-for-v1/README.md) | Deferred (directory) | Proposal-stage items explicitly not part of V1: the `Identity` module's still-open GitHub-now/Google-Apple-later OAuth and guest→account conversion work (`out-of-scope-for-v1/login/`). The email/password half of that same original folder shipped as the Dec 10 milestone and was retired to [`../Foundational/design-notes.md`](../Foundational/design-notes.md) — see [`out-of-scope-for-v1/README.md`](out-of-scope-for-v1/README.md). |
| [`track-a/`](track-a/README.md) | Feature proposals (directory) | Track A (Immersion): the discovery proposal ([`track_a_initial_proposal.md`](track-a/track_a_initial_proposal.md) — purpose, constraints, tone, open questions) and its function-oriented design ([`track_a_functional_oriented_design.md`](track-a/track_a_functional_oriented_design.md) — data-flow diagrams, structure charts, data dictionary, and the six data flows across the Track A ↔ Track B boundary, with eight open questions for the Track B collaborator). |
| [`implementation_proposal.md`](implementation_proposal.md) | Implementation proposal | The origin concept blueprint ([`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md)) brought up to date and shaped for building: what changed since it was written, the reconciled feature set and data model, the module map, and a ten-stage ladder where each stage has a runnable exit test and named blockers. Ready to promote to [`../Implementation/`](../Implementation/README.md) once a developer commits to stage 1. |

Remaining candidates for this folder: Track B (`ReflexArena`) and Track C (`Social`) docs are covered only by [`reflex_arena.md`](reflex_arena.md) and the feature table in [`implementation_proposal.md`](implementation_proposal.md). The gaps the Track A design exposes (per-user placement/Focus Track state, a word↔sentence link, per-word sprint telemetry) each need a schema decision before the stage that depends on them — see [`implementation_proposal.md`](implementation_proposal.md) §5 and §9.

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.
