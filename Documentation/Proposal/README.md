# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`reflex_arena.md`](reflex_arena.md) | Feature proposal | Track B (Reflex Arena) target design with explicit **V1 vs. Later** scope: `grapheme_count` vs. `effort_units`, context disambiguation and lemma-based pool, Net Score + accuracy + proportional skip penalty, balanced batches, the `/start` → `/begin` → `/submit` wire contract and anti-cheat checks, per-language leaderboards, Spanish dead-key input and the on-screen keyboard, modalities and modes (Text now; Image, Audio, Script Drill, Zen/Gauntlet later), accepted limitations, the Track A interlocks, and a decision register of settled / proposed / open questions. Stages 1–4 are specified in the [Reflex Arena ladder](../Implementation/README.md). |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (hosting cold-starts, cross-origin auth, Neon pooling, job idempotency, word-ID stability, GenAI QC, observability, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |
| [`login/`](https://github.com/Reflexive-Language-Learning-App/main-application/tree/rajkumar-work/Documentation/Proposal/out-of-scope-for-v1/login/README.md) | Feature proposal (directory) | `Identity` module account handling: login/sessions, GitHub-now/Google-Apple-later OAuth, registration, email verification, password reset, and guest→account conversion. Checked against four references (Directus, `fastapi-users`, Plane, Supabase Auth/GoTrue) — see [`login/README.md`](login/README.md) for which doc used which source. Depends on `pre_implementation_decisions.md` §4 (cross-origin auth) being resolved first. |
| [`track-a/`](track-a/README.md) | Feature proposals (directory) | Track A (Immersion): the discovery proposal ([`track_a_initial_proposal.md`](track-a/track_a_initial_proposal.md) — purpose, constraints, tone, open questions) and its function-oriented design ([`track_a_functional_oriented_design.md`](track-a/track_a_functional_oriented_design.md) — data-flow diagrams, structure charts, data dictionary, and the six data flows across the Track A ↔ Track B boundary, none live in Track B's V1). |
| [`implementation_proposal.md`](implementation_proposal.md) | Implementation proposal | The origin concept blueprint ([`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md)) brought up to date and shaped for building: what changed since it was written, the reconciled feature set and data model, the module map, and a two-lane stage ladder (Track B's stages as one-liners with a firmness label, Track A's TA-1 to TA-8 proposed). Ready to promote to [`../Implementation/`](../Implementation/README.md) once a developer commits to a Track A stage. |

Remaining candidates for this folder: Track C (`Social`) has no proposal of its own beyond the feature table in [`implementation_proposal.md`](implementation_proposal.md). The schema gaps the Track A design exposes (per-user placement and Focus Track state, a word↔sentence link) each need a decision before the stage that depends on them — see [`implementation_proposal.md`](implementation_proposal.md) §5 and §9.

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.
