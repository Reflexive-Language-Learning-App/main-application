# Track A — Initial Implementation, Core Loop

Target design: [`../Proposal/track-a-v1/track_a_v1.md`](../Proposal/track-a-v1/track_a_v1.md). This ladder records what is built, in what order, and how each stage is checked. Stages are detailed when they become `current`.

Decisions for the finished stages: [design notes](../Foundational/design-notes.md#track-a-immersion-v1-core-loop-ta-1-to-ta-3). V1 compromises: [`track-a.md`](../Foundational/out-of-scope-for-v1/track-a.md). Code comments that cite §3 or §4 of this doc refer to its version at commit `69ed3d8`.

## Build Ladder

| Stage | Scope | Status |
| --- | --- | --- |
| TA-1 | Scheduling core | done |
| TA-2 | Per-learner state | done |
| TA-3 | Core loop: learn batches and review sessions, API and UI | done |
| TA-3.5 | Topic lessons, resumable practice, due-only Review and [Spanish pilot rollout](../../Source-code/Backend/extra_content/TA35.md) | done for development · learner checks move to [pre-release testing](#pre-release-testing) |
| TA-4 | [Jumbler and Cloze](../Proposal/track-a-v1/ta-4.md) (A4, A5) · [Arena boundary](../Proposal/track-a-v1/arena-intersection.md) | done for development · [experimental engine](../../Source-code/Backend/extra_content/TA4_RETRIEVAL.md) paused through V1 · G2 pending |
| TA-5 | Placement and Pronunciation (A1, A6) | **in progress** · planning and baseline checks |
| TA-6 | GenAI jobs, Lyric/Text Lab, Daily Culture Drill, grammar card (A7, A8) | queued |
| TA-7 | First cross-track flow: `add_to_study_deck` | queued |
| TA-8 | Closed pool and telemetry | queued — not staged |

## TA-5 in progress

As of 2027-01-02 the active work is placement and pronunciation planning. Implementation and learner validation are still ahead. Rerun the baseline below and trace how A2 reads `placement_rank`. Verify that returning learners keep their progress and that the Common pool and its sentence counts respect placement. Decide O4 before connecting speech scores to review scheduling.

## Pre-release testing
nTA-4 is closed for development. Keep standard practice as the default. Limit the experimental engine to critical fixes until V1 is complete. Follow the [sentence practice checks](../Proposal/track-a-v1/ta-4.md#before-wider-release) for G2, bilingual review, independent meaning checks and delayed transfer.

TA-3.5 is closed for development. These remain before release:

- Learner trial: unaided recall about 24 hours after a lesson, with people who do not know Spanish. Set the pass mark beforehand.
- Manual browser cases: a deliberate miss, a reload midway through recap, and a due review.
- Playwright Track A tests and the [release checks](../../Source-code/Tests/track-a-reliability.md#release-checks), including a physical phone.

## Open decisions

| Stage | Open |
|---|---|
| TA-4 | G2: link sentences to senses and assign seed ownership. The pilot counts existing progress with a future due date, including legacy records. Test both Jumbler and Cloze against the same eligible sense. |
| TA-5 | O4: does Pronunciation update FSRS |
| TA-6 | job redelivery semantics; review of GenAI output before it goes live |
| TA-7 | O1: who writes `user_word_progress` |
| TA-8 | O2: what "studied" means; O5: how reflex telemetry becomes a rating |

## Baseline (Axiom 6)

2026-12-21, after TA-3: backend 177 passed on local PostgreSQL 16; frontend 451 passed in 24 files; production build succeeds; the answer-timing migration upgrades, downgrades and matches the models. The Playwright E2E, Neon and a manual browser run were not checked. Re-run before starting each stage.

2026-12-30, TA-3.5 at `604fe2f`: backend 286 passed on local PostgreSQL 16 (CI uses 18); frontend 487 passed in 30 files; production build and PWA check succeed; migrations upgrade an empty database to `a35f20261228` and match the models. The developer also reports a short manual session in the web app before a stakeholder meeting (browser and steps not recorded). Not checked in this run: Playwright E2E, Neon, a manual browser run, the curated ZIP import against real data, and the [release checks](../../Source-code/Tests/track-a-reliability.md#release-checks). No learner trial or next-day recall study has been run.
