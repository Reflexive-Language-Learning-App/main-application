# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`reflex_arena.md`](reflex_arena.md) | Feature proposal | Track B (Reflex Arena) target design with explicit **V1 vs. Later** scope: `grapheme_count` vs. `effort_units`, context disambiguation, Net Score + accuracy + proportional skip penalty, balanced batches, the `/start` → `/begin` → `/submit` wire contract and anti-cheat checks, Spanish dead-key input and the on-screen keyboard, Japanese Romaji/JIS (later), input-method labelling, modalities and modes (Text now; Image, Audio, Zen/Gauntlet later), per-language leaderboards, accepted limitations, and a decision register of settled / proposed / open questions. Stages 1–2 are being built — see the [Reflex Arena ladder](../Implementation/README.md). |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (hosting cold-starts, cross-origin auth, Neon pooling, job idempotency, word-ID stability, GenAI QC, observability, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |
| [`login/`](login/README.md) | Feature proposal (directory) | `Identity` module account handling: login/sessions, GitHub-now/Google-Apple-later OAuth, registration, email verification, password reset, and guest→account conversion. Checked against four references (Directus, `fastapi-users`, Plane, Supabase Auth/GoTrue) — see [`login/README.md`](login/README.md) for which doc used which source. Depends on `pre_implementation_decisions.md` §4 (cross-origin auth) being resolved first. |

Remaining candidates for this folder: Track A (Immersion) feature specs and the full relational data schema sketched in [`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md) — none of those are settled yet, and each needs its own proposal before it can graduate to [`../Foundational/`](../Foundational/README.md).

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.
