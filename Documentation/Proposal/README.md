# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`reflex_arena.md`](reflex_arena.md) | Feature proposal | Track B mechanics & Track C scoring/leaderboard rules: `grapheme_count` vs. `effort_units`, context disambiguation, Japanese Romaji/JIS setup, `Net Score` + `Typing Accuracy %` + proportional skip penalty, struggling-word rolling baseline, 30-word rolling prefetch & Endless mode, 10 curated language leaderboards, private Profile stats, and the end-of-sprint wire/anti-cheat contract. |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (hosting cold-starts, cross-origin auth, Neon pooling, job idempotency, word-ID stability, GenAI QC, observability, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |
| [`login/`](login/README.md) | Feature proposal (directory) | `Identity` module account handling still open: GitHub-now/Google-Apple-later OAuth and guest→account conversion. Login/sessions, registration, email verification, and password reset shipped as the Dec 10 milestone and were retired to [`../Foundational/design-notes.md`](../Foundational/design-notes.md) per the lifecycle rule. Checked against four references (Directus, `fastapi-users`, Plane, Supabase Auth/GoTrue) — see [`login/README.md`](login/README.md) for which doc used which source. `pre_implementation_decisions.md` §4 (cross-origin auth) is now resolved. |
|[`track_a_initial_proposal.md`](track_a_initial_proposal.md)| Holds Open Questions and Design Decisions for Track A |  This proposal is an early draft. Sections 1–3 below are synthesized directly from a layered UI/UX discovery (Layers 0 and 1 of a 6-layer dependency stack: object's job → real need → user's state → honest tone → hard constraints → visual vocabulary → attention). Nothing here should be read as covering Layers 2–6 — those are listed as open in Section 5 and have not been decided yet. |

Remaining candidates for this folder: Track A (Immersion) feature specs and the full relational data schema sketched in [`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md) — none of those are settled yet, and each needs its own proposal before it can graduate to [`../Foundational/`](../Foundational/README.md).

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.
