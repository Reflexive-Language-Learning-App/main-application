# V1 Implementation Proposal

> **Status:** Proposal (not committed to — promote to [`../Implementation/`](../Implementation/README.md) when a developer commits to stage 1)
> **Derived from:** [`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md) — the origin concept blueprint, kept unchanged as history — updated against everything decided since
> **Reconciled with:** [`reflex_arena.md`](reflex_arena.md), [`track-a/`](track-a/README.md), [`pre_implementation_decisions.md`](pre_implementation_decisions.md), [`../Foundational/tech_stack.md`](../Foundational/tech_stack.md), [`../Foundational/architecture.md`](../Foundational/architecture.md), [`../Foundational/design-notes.md`](../Foundational/design-notes.md)
> **Baseline:** backend 89 tests and frontend 124 tests pass. Only Identity & Auth is built. `Immersion`, `ReflexArena`, `Content` and `Social` are empty routing stubs.

## 0. Falsifiable question (per `AGENTS.md`)

> **Can V1 be cut into a ladder of stages where every stage ends in a runnable test and no stage depends on a contract that is still undefined?**

Checked in **§8**. Short answer: **not yet.** Only stage 0 is free of open decisions. Every later stage depends on at least one, but the list is short, each item is named, and stage 1's already has a documented candidate.

---

## 1. What this document is

`initial Idea.md` is what its name says: the first idea. It was written before the stack, the Track B mechanics, the Track A constraints, or the auth work existed, and parts of it are now wrong (§3). This document is the same product brought up to date and shaped for building: the feature set (§4), the data model (§5), the module map (§6), and a stage ladder (§7). When someone commits to building it, `git mv` it to `Implementation/` and turn §7 into the ladder table.

Product vision, the two-tier language model, and the three tracks are unchanged from the origin draft and are not restated at length here.

**Intentional cuts that stay cut** (origin §1, plus later cuts): no exam-pass-readiness claims (progress is shown as frequency-coverage tiers: Core 500, Everyday 1,500, Fluent 3,500, Native 8,000+); no flashing working-memory modes; no live LLM dictionary lookups; no voice mode inside timed sprints; no live chat; BYOK deferred; no public "Most Improved" leaderboard (§3).

---

## 2. Scope at a glance

| Track | Module | Features | V1 intent |
| :--- | :--- | :--- | :--- |
| A — Immersion | `Immersion` | A1 Primer and placement, A2 Smart Queue, A3 Learn Batches, A4 Jumbler, A5 Cloze, A6 Pronunciation, A7 Lyric/Text Lab, A8 Daily Drill | Core loop (A2, A3, A4, A5) first; A1, A6, A7, A8 after |
| B — Reflex Arena | `ReflexArena` | B1 Customizer, B2 Arithmetic, B3 Key-mapper, B4 Sprint engine, B5 Telemetry | Per [`reflex_arena.md`](reflex_arena.md) |
| C — Accounts and social | `Identity`, `Social` | C1 Accounts (email/password shipped), C2 Leaderboards, C3 Public decks | Leaderboards and decks after ranked submission exists |
| Shared | `Content` | Seeded vocabulary, sentences, media, async GenAI jobs | Foundation for everything |

---

## 3. What changed since the origin draft

| Origin draft says | Current position | Source |
| :--- | :--- | :--- |
| Next.js + React frontend | Vue 3 + TypeScript + Vite PWA, Pinia, Vue Router, Tailwind | `tech_stack.md` §2.1 |
| Supabase Auth and Postgres | `fastapi-users` DB-backed sessions (shipped); Neon Postgres 18 in the cloud, local Docker `postgres:18` for dev and tests | `design-notes.md`; `tech_stack.md` §2.4 |
| Google OAuth + email; guest mode in C1 | Email/password shipped. GitHub OAuth, guest mode and rate limiting are not built and are out of V1 | `design-notes.md`; `out-of-scope-for-v1/` |
| `profiles.id` is a FK to `auth.users` | FK to the `user` table; `profiles` itself is not built yet | `identity/models.py`, migrations |
| Keyboard maps for 10 languages from `simple-keyboard-layouts` | 9 from the library plus a custom Tamil layout | `tech_stack.md` §2.2 |
| Timers 30/60/120/180s | 30s and 60s core; 120s unranked only; 180s dropped; Endless (unranked) added | `reflex_arena.md` §7, §8.1, §10 |
| B4 prefetches the whole 60-word batch | Rolling 30-word batches, next fetch at 15 remaining; media preloaded 5–8 words ahead | `reflex_arena.md` §7 |
| `vocabulary.char_length` | Replaced by `grapheme_count` (display, filters) and `effort_units` (scoring). Adds `context_hint`, and word identity keyed on `(language_code, target_word, reading, sense_tag)` | `reflex_arena.md` §2–3; `pre_implementation_decisions.md` §7 |
| C2 public "Most Improved" tab | Cut. Progress lives on a private Profile/Stats page | `reflex_arena.md` §8.2 |
| C2 anti-cheat: `score × 250ms ≤ duration` | Replaced by a server-side `sprint_session`, one end-of-sprint `POST`, recomputed score, speed ceiling and cadence checks | `reflex_arena.md` §9 |
| Ranked score = words solved | `Net Score` from solved effort units × typing accuracy minus skip penalties, with a defined tie-break chain | `reflex_arena.md` §5 |
| Build order: Track B core before Track A core | Open — see §7. Track A produces the signal Track B's closed pools need, but Ranked/Open-pool play needs none of it | `track-a/track_a_initial_proposal.md` §1; `track-a/track_a_functional_oriented_design.md` §7 |
| Track A is available on any viewport | Track A hard-blocks mobile for V1. Track B falls back to the OS keyboard. Unreconciled | `track-a/…design.md` F5 |
| GenAI model/hosting choice | Still deferred; the swappable `LLM_PROVIDER` boundary is settled | `architecture.md`; origin §4 |

---

## 4. Feature set

Each row keeps the origin feature and adds only what later documents changed or exposed. Post-V1 "enterprise" upgrades in the origin table stay post-V1 and are not repeated.

### Track A

| ID | Feature | V1 behaviour | Updated notes |
| :--- | :--- | :--- | :--- |
| A1 | Onboarding and Script Primer | 10-question placement sets the starting frequency rank; interactive alphabet grids with pre-generated audio | The starting rank has no column yet (§5, G1) |
| A2 | Focus Tracks and Smart Queue | Four Focus Tracks; session = 40% due + 30% slow-reflex + 30% fresh, via `py-fsrs` | The slow-reflex slice is empty for a new learner; fallback rule undecided (O3 in the design doc). Focus Track has no column yet |
| A3 | Dual-coded Learn Batches | 5–8 words with script, reading, 0.75x/1.0x audio, sentence, image for `is_visualizable` words | — |
| A4 | Sentence Jumbler | Chunked Tatoeba sentences containing studied words | Needs a word↔sentence link that does not exist (G2) |
| A5 | Cloze Reader | Masked target words, POS- and length-matched distractors or typing | Same link (G2); distractors use `pos` and `grapheme_count` |
| A6 | Pronunciation Studio | Browser `SpeechRecognition`, Levenshtein/phonetic score | Whether it updates FSRS is undecided (O5) |
| A7 | Lyric and Text Lab | `.mp3` or pasted text to 8–12 words, 2–4 notes, 5 cloze questions, "Push to Reflex Arena"; 3 bundled sample songs | Asynchronous via events; never blocks a request |
| A8 | Daily Culture Drill | Per-locale cron, 3 difficulty variants, 15-question pool (10 served), 30-day non-repeat log | Pre-seeded rows keep demos from stalling on external APIs |

Track A constraints that apply to every A-feature (from [`track-a/track_a_initial_proposal.md`](track-a/track_a_initial_proposal.md)): functional over polished; no streak-guilt or loss-framed copy; no mid-exercise resume; desktop-only with a hard block; accessibility out of V1; English-only content that must not hard-code a single language into layout or architecture; ES2023 build target; no hard runtime dependency on a live LLM.

### Track B

Specified in [`reflex_arena.md`](reflex_arena.md); not restated. Feature IDs B1–B5 are unchanged. The mechanics that shape the data model are `effort_units` scoring (§2), the `context_hint` pipeline (§3), the Japanese input toggle (§4), `Net Score` and the skip penalty (§5), struggling-word detection (§6), and the three-call wire contract (§9).

### Track C

| ID | Feature | V1 behaviour | Updated notes |
| :--- | :--- | :--- | :--- |
| C1 | Accounts | Email/password with sessions, verification, reset, deactivation (shipped) | Verification is soft-gated; ranked leaderboard submission is the first route that requires it |
| C2 | Ranked leaderboards | 10 pages (one per Tier-1 language), curated presets, `View Details` modal | `60s Standard` default; custom configs are unranked |
| C3 | Public decks | `is_public` plus upvote counter on Lyric/culture decks | Upvotes would be written by `Social` to a table `Immersion` owns; ownership needs a rule |

---

## 5. Data model

The origin draft's 10 tables, updated. "Owner" is the module that should write the table.

| Table | Owner | Changes since origin |
| :--- | :--- | :--- |
| `profiles` | `Identity` | FK to `user`. Adds `longest_streak`, `ja_input_mode` (`romaji` / `jis_kana`) |
| `languages` | `Content` | none |
| `vocabulary` | `Content` | `char_length` → `grapheme_count` + `effort_units`; adds `context_hint`, `sense_tag`; stable ID over `(language_code, target_word, reading, sense_tag)` |
| `word_images` | `Content` | none |
| `sentences` | `Content` | none |
| `user_word_progress` | `Immersion` | none to columns; write access only through `Immersion`'s public functions (design doc §5.2) |
| `sprint_session` *(new)* | `ReflexArena` | `session_id`, `started_at`, `expires_at`, issued batches; server time, not process clock |
| `sprint_runs` | `ReflexArena` | Append-only; indexed on `(language_code, is_ranked, score DESC, sec_per_word ASC)` and `(user_id, language_code, created_at DESC)` |
| `user_modality_baselines` *(new)* | `ReflexArena` | `(user_id, language_code, modality, rolling_median_ms_per_unit, sample_count, updated_at)` |
| `user_custom_decks` | `Immersion` | none |
| `daily_culture_drills` | `Content` | none |
| `daily_topic_history` | `Content` | none |

**Gaps the two proposals expose** (evidence in `track-a/track_a_functional_oriented_design.md` §9). Each needs a decision before the dependent stage:

- **G1** — per-user, per-language Track A state: placement rank and Focus Track.
- **G2** — a word↔sentence link so A4 and A5 can find sentences containing a given word.
- **G3** — per-word sprint telemetry (reaction, deletions, skip) and a stored `is_struggling`, if "Graduated Words" stays in V1.

**Engineering rules that carry over unchanged:** NFC-normalize input and answers before grading; store valid variants in `accepted_answers` (e.g. `["かさ", "傘"]`); attach images only to `is_visualizable` words; keep 3 bundled sample songs and pre-seeded drills for offline demos. Database rules: Alembic migrations; SQLAlchemy 2.0 async; no extensions outside Neon's supported set; point the engine at Neon's pooled endpoint (`pre_implementation_decisions.md` §5).

---

## 6. Module map and dependencies

```mermaid
flowchart LR
    Identity["Identity<br/>(built)"]
    Content["Content<br/>seeded data, GenAI jobs"]
    Immersion["Immersion<br/>Track A"]
    Arena["ReflexArena<br/>Track B"]
    Social["Social<br/>leaderboards, decks"]

    Immersion --> Content
    Arena --> Content
    Arena -->|"public functions"| Immersion
    Immersion -->|"public functions"| Arena
    Social -->|"reads"| Arena
    Immersion --> Identity
    Arena --> Identity
    Social --> Identity
```

Rule from `architecture.md`: a module depends on another's public interface, never its internals. The `Immersion` ↔ `ReflexArena` pair is the only two-way dependency; its six flows and the functions that carry them are in [`track-a/track_a_functional_oriented_design.md`](track-a/track_a_functional_oriented_design.md) §5.2 and §7. `Social` reading `sprint_runs` is a one-way read of a table `ReflexArena` owns, and should go through a function for the same reason.

---

## 7. Proposed stage ladder

Each stage is small enough to ship and revert alone, per the `Implementation/` rules, and ends in a test that can fail. Before any stage starts, rerun the baseline (Axiom 6). Stages are not estimated in days: the Track A deadline in `track-a/track_a_initial_proposal.md` §2 is a calendar constraint, not an effort estimate, and there is no velocity data yet to estimate from.

| # | Stage | Question it answers | Exit test | Blocked by |
| :-: | :--- | :--- | :--- | :--- |
| 0 | Verify baseline | Is the existing build healthy? | Backend and frontend suites green | — |
| 1 | Content schema + seed one language | Can the pipeline take a language from corpora to rows, with stable word IDs? | Seeding the same language twice leaves every `vocabulary.id` unchanged | Stable-ID strategy: the hash basis is specified (`reflex_arena.md` §3.1) but `pre_implementation_decisions.md` §7 is not marked resolved |
| 2 | `Immersion` public interface | Can another module read and write learning state through functions only? | Tests call the six functions; a lint/import check shows no other module imports `Immersion` internals | **O1, O2, O6** in the design doc; **G1** |
| 3 | A2 + A3 core loop | Can a new learner go from "unknown word" to a scheduled review? | End-to-end: seeded user completes a batch and `due_at` moves | Stage 1, 2; cold-start rule **O3** |
| 4 | A4 + A5 | Can sentence exercises use studied words? | A jumbled and a cloze exercise are generated for a studied word and graded under NFC | Stage 3; **G2** |
| 5 | Track B Ranked core (Open pool) | Does the three-call wire contract hold up to a replayed and a tampered submission? | Replay, late submit and forged `word_id` are rejected; score recomputed on the server | Stage 1 only — no Track A dependency |
| 6 | Track B closed pools + telemetry to Track A | Does reflex telemetry change what Track A schedules? | A struggled word appears in the next A2 slow slice; Ranked and Arithmetic runs change nothing | Stage 2, 3, 5; **O6**, **O7** |
| 7 | A1 + A6 | Can a learner be placed and practise speaking? | Placement sets a rank that P2 uses | Stage 3; **G1**; **O5** |
| 8 | GenAI: `LLM_PROVIDER`, A7, A8, memory hook, grammar card | Do async jobs stay off the request path and survive redelivery? | Duplicate delivery of one job inserts one deck; request path has no LLM call | Stage 1; at-least-once vs at-most-once job delivery, still open in `pre_implementation_decisions.md` §6 |
| 9 | C2 + C3 | Can ranked results be shown fairly per language? | Leaderboard orders by the tie-break chain; unverified email cannot submit a ranked score | Stage 5; timeframe choice (All-Time only vs plus Weekly, `reflex_arena.md` §10–11); the verified-email gate is already built |

Stage 5 does not wait for stages 2–4, so the Track B collaborator can build it in parallel with Track A's stages 2–4. Which of A-first or B-first runs *as the single next stage* is a sequencing choice for the two track owners, not a technical constraint.

---

## 8. Check against the question in §0

Going down the "Blocked by" column of §7:

- **Stage 0** has no open decision.
- **Stages 1 and 5** depend on one: the stable word-ID strategy. A candidate exists (hash over `(language_code, target_word, reading, sense_tag)`), so this is a confirmation, not a research task.
- **Stages 2, 3, 4, 6, 7** each depend on Track A ↔ Track B or schema decisions: O1, O2, O3, O5, O6, O7 in the design doc and gaps G1, G2.
- **Stages 8 and 9** each depend on one `pre_implementation_decisions.md` / `reflex_arena.md` item (job delivery semantics; leaderboard timeframe).

So the answer is **no, not yet** — but the work to make it yes is a short list of decisions, and the two that unblock the most are **O1** (who owns `user_word_progress` writes) and **O6** (how reflex telemetry becomes an FSRS rating). Both belong to the developers and the Track B collaborator, not to analysis.

This is a plan checked against documents. It says nothing about effort or whether the stages are the right size. Stages 0 and 1 are the first runnable experiment, and the first thing that can contradict this document.

---

## 9. Open decisions that gate this proposal

| Decision | Where it lives | Needed by |
| :--- | :--- | :--- |
| Who owns `user_word_progress` writes; what "studied" means; how reflex telemetry maps to an FSRS rating | design doc O1, O2, O6 | Stage 2 |
| Placement rank, Focus Track and word↔sentence storage | G1, G2 above | Stages 2, 4 |
| Per-word sprint telemetry vs dropping "Graduated Words" | G3 / design doc O7 | Stage 6 |
| One mobile policy for the app | design doc F5 / O8 | Before any UI work |
| Render cold-start vs the "open and sprint" loop | `pre_implementation_decisions.md` §3 | Before the first demo |
| GenAI output review before content goes live | `pre_implementation_decisions.md` §8 | Stage 8 |
| Leaderboard timeframe (All-Time only, or add Weekly) | `reflex_arena.md` §10–11 | Stage 9 |
