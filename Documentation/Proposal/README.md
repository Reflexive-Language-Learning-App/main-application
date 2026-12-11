# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`reflex_arena.md`](reflex_arena.md) | Feature proposal | Track B mechanics & Track C scoring/leaderboard rules: `grapheme_count` vs. `effort_units`, context disambiguation, Japanese Romaji/JIS setup, `Net Score` + `Typing Accuracy %` + proportional skip penalty, struggling-word rolling baseline, 30-word rolling prefetch & Endless mode, 10 curated language leaderboards, private Profile stats, and the end-of-sprint wire/anti-cheat contract. |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (hosting cold-starts, cross-origin auth, Neon pooling, job idempotency, word-ID stability, GenAI QC, observability, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |
| [`out-of-scope-for-v1/`](out-of-scope-for-v1/README.md) | Deferred (directory) | Proposal-stage items explicitly not part of V1: the `Identity` module's still-open GitHub-now/Google-Apple-later OAuth and guest→account conversion work (`out-of-scope-for-v1/login/`). The email/password half of that same original folder shipped as the Dec 10 milestone and was retired to [`../Foundational/design-notes.md`](../Foundational/design-notes.md) — see [`out-of-scope-for-v1/README.md`](out-of-scope-for-v1/README.md). |
|[`track_a_initial_proposal.md`](track_a_initial_proposal.md)| Holds Open Questions and Design Decisions for Track A |  This proposal is an early draft. Sections 1–2 are synthesized from Layers 0–1 of a 6-layer UI/UX discovery conversation (object's job → real need → user's state → honest tone → hard constraints → visual vocabulary → attention). Sections 5–7 (appended in a later pass) cover Layers 2–4 the same way. Nothing here should be read as covering Layers 5–6 — those remain open in Section 4 and have not been decided yet. This is an incremental doc: earlier sections are not rewritten as later layers settle, only appended to. |

Remaining candidates for this folder: Track A (Immersion) feature specs and the full relational data schema sketched in [`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md) — none of those are settled yet, and each needs its own proposal before it can graduate to [`../Foundational/`](../Foundational/README.md).

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.
