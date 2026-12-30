# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`reflex_arena.md`](reflex_arena.md) | Feature proposal | Spanish text sprints, grading, sampling, session contracts and leaderboard design. [Local acceptance through Stage 4.5](../Implementation/arena-acceptance.md) · [Hosted verification pending](../Implementation/arena-deployment.md) |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (hosting cold-starts, cross-origin auth, Neon pooling, job idempotency, word-ID stability, GenAI QC, observability, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |
| [`login/`](https://github.com/Reflexive-Language-Learning-App/main-application/tree/rajkumar-work/Documentation/Proposal/out-of-scope-for-v1/login/README.md) | Feature proposal (directory) | `Identity` module account handling: login/sessions, GitHub-now/Google-Apple-later OAuth, registration, email verification, password reset, and guest→account conversion. Checked against four references (Directus, `fastapi-users`, Plane, Supabase Auth/GoTrue) — see [`login/README.md`](out-of-scope-for-v1/login/README.md) for which doc used which source. Depends on `pre_implementation_decisions.md` §4 (cross-origin auth) being resolved first. |
| [Track A](track-a-v1/README.md) | Immersion | TA-1 through TA-3.5 are development-complete. See the [implementation index](../Implementation/README.md) for release checks and TA-4 planning. The directory also retains the original proposals and design history. |

Remaining candidates for this folder: Track C (`Social`) has no proposal of its own beyond the feature table in [`track_a_superseded_material.md`](track-a-v1/track_a_superseded_material.md). The schema gaps the Track A design exposes (per-user placement and Focus Track state, a word↔sentence link) each need a decision before the stage that depends on them — see [`track-a-v1/track_a_v1.md`](track-a-v1/track_a_v1.md) §5 and §9.

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.
