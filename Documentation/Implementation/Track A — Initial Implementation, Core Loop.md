# Track A — Initial Implementation, Core Loop

Target design: [`../Proposal/track-a-v1/track_a_v1.md`](../Proposal/track-a-v1/track_a_v1.md). This ladder records what is built, in what order, and how each stage is checked. Stages are detailed when they become `current`.

Decisions for the finished stages: [design notes](../Foundational/design-notes.md#track-a-immersion-v1-core-loop-ta-1-to-ta-3). V1 compromises: [`track-a.md`](../Foundational/out-of-scope-for-v1/track-a.md). Code comments that cite §3 or §4 of this doc refer to its version at commit `69ed3d8`.

## Build Ladder

| Stage | Scope | Status |
| --- | --- | --- |
| TA-1 | Scheduling core | done |
| TA-2 | Per-learner state | done |
| TA-3 | Core loop: learn batches and review sessions, API and UI | done |
| TA-3.5 | Topic lessons, resumable practice, due-only Review and [Spanish pilot rollout](../../Source-code/Backend/extra_content/TA35.md) | **current** · local verification, pending learner trial |
| TA-4 | Sentence exercises: Jumbler and Cloze (A4, A5) | planning, pending TA-3.5 and G2 |
| TA-5 | Placement and Pronunciation (A1, A6) | queued |
| TA-6 | GenAI jobs, Lyric/Text Lab, Daily Culture Drill, grammar card (A7, A8) | queued |
| TA-7 | First cross-track flow: `add_to_study_deck` | queued |
| TA-8 | Closed pool and telemetry | queued — not staged |

## Open before a stage starts

| Stage | Open |
|---|---|
| TA-4 | G2, and which stage seeds `sentences` |
| TA-5 | O4: does Pronunciation update FSRS |
| TA-6 | job redelivery semantics; review of GenAI output before it goes live |
| TA-7 | O1: who writes `user_word_progress` |
| TA-8 | O2: what "studied" means; O5: how reflex telemetry becomes a rating |

## Baseline (Axiom 6)

2026-12-21, after TA-3: backend 177 passed on local PostgreSQL 16; frontend 451 passed in 24 files; production build succeeds; the answer-timing migration upgrades, downgrades and matches the models. The Playwright E2E, Neon and a manual browser run were not checked. Re-run before starting each stage.
