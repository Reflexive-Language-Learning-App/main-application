# V1 Implementation Proposal

> **Status:** Proposal (not committed to — promote to [`../Implementation/`](../Implementation/README.md) when a developer commits to a Track A stage)
> **Derived from:** [`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md) — the origin concept blueprint, kept unchanged as history — updated against everything decided since
> **Reconciled with:** [`reflex_arena.md`](reflex_arena.md) (Track B target design), the Track B build ladder [`../Implementation/Reflex Arena — Initial Implementation, Spanish Pilot.md`](../Implementation/Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md), [`track-a/`](track-a/README.md), [`pre_implementation_decisions.md`](pre_implementation_decisions.md), [`../Foundational/tech_stack.md`](../Foundational/tech_stack.md), [`../Foundational/architecture.md`](../Foundational/architecture.md), [`../Foundational/design-notes.md`](../Foundational/design-notes.md)
> **Baseline:** backend 89 tests and frontend 124 tests pass (run 2026-12-12; later commits are docs-only). Only Identity & Auth is built. `Immersion`, `ReflexArena`, `Content` and `Social` are empty routing stubs.

## 0. Falsifiable question (per `AGENTS.md`)

> **Can V1 be laid out as two lanes (Track A and Track B) that share only one stage, the Spanish vocabulary seed, and never block each other until the first cross-track data flow — with every stage ending in a runnable test?**

Checked in **§8**. Short answer: **yes for the lane structure; not yet for most stages.** Only TB-1 (then TB-2), and TA-1 have no open decision ahead of them; every other stage waits on a named decision.

---

## 1. What this document is

`initial Idea.md` is what its name says: the first idea. It was written before the stack, the Track B mechanics, the Track A constraints, or the auth work existed, and parts of it are now wrong (§3). This document is the same product brought up to date and shaped for building: the feature set (§4), the data model (§5), the module map (§6), and a stage ladder (§7).

**Track B's ladder is not copied here.** It already exists as its own implementation doc, which is the source of truth for Track B stages. This document lists those stages in one line each so Track A's stages can be ordered against them, and says how settled each is. When someone commits to a Track A stage, `git mv` this document to `Implementation/` and turn the Track A lane of §7 into its own ladder.

Product vision, the two-tier language model, and the three tracks are unchanged from the origin draft and are not restated here.

**Intentional cuts that stay cut** (origin §1, plus later cuts): no exam-pass-readiness claims (progress is shown as frequency-coverage tiers: Core 500, Everyday 1,500, Fluent 3,500, Native 8,000+); no flashing working-memory modes; no live LLM dictionary lookups; no voice mode inside timed sprints; no live chat; BYOK deferred; no public "Most Improved" leaderboard; no 180-second sprint.

---

## 2. Scope at a glance

| Track | Module | Features | V1 intent |
| :--- | :--- | :--- | :--- |
| A — Immersion | `Immersion` | A1 Primer and placement, A2 Smart Queue, A3 Learn Batches, A4 Jumbler, A5 Cloze, A6 Pronunciation, A7 Lyric/Text Lab, A8 Daily Drill | Core loop (A2, A3) first; the rest after. Proposed, not yet committed |
| B — Reflex Arena | `ReflexArena` | B1 Customizer, B2 Arithmetic, B3 Key-mapper, B4 Sprint engine, B5 Telemetry | **Spanish, Text, Open pool** (Stages 1–5 of Track B's ladder). Struggling detection, Closed pool, FSRS write-back, Profile dashboard and Arithmetic are **Later** |
| C — Accounts and social | `Identity`, `Social` | C1 Accounts (email/password shipped), C2 Leaderboards, C3 Public decks | C2 is Track B Stage 5; C3 comes with Track A's Lyric Lab |
| Shared | `Content` | Seeded vocabulary, sentences, media, async GenAI jobs | The Spanish vocabulary seed is the one shared stage |

---

## 3. What changed since the origin draft

| Origin draft says | Current position | Source |
| :--- | :--- | :--- |
| Next.js + React frontend | Vue 3 + TypeScript + Vite PWA, Pinia, Vue Router, Tailwind | `tech_stack.md` §2.1 |
| Supabase Auth and Postgres | `fastapi-users` DB-backed sessions (shipped); Neon Postgres 18 in the cloud, local Docker `postgres:18` for dev and tests | `design-notes.md`; `tech_stack.md` §2.4 |
| Google OAuth + email; guest mode in C1 | Email/password shipped. GitHub OAuth, guest mode and rate limiting are not built and are out of V1 | `design-notes.md`; `out-of-scope-for-v1/` |
| `profiles.id` is a FK to `auth.users` | FK to the `user` table; `profiles` itself is not built yet, and a public display name is needed before the leaderboard (#35) | `identity/models.py`; `reflex_arena.md` §9.2 |
| Ten Tier-1 languages seeded together | One language at a time: generic engine → Spanish pilot → Japanese (Stage 6) → the rest as data (Stage 12) | `reflex_arena.md` §1, §12 |
| Keyboard maps for 10 languages from `simple-keyboard-layouts` | 9 from the library plus a custom Tamil layout; V1 ships only the Spanish layout as data | `tech_stack.md` §2.2; `reflex_arena.md` §10.2 |
| Timers 30/60/120/180s; Endless mode with checkpoints | 30s and 60s in V1; `120s` Later and Unranked; 180s cut; checkpoints dropped from V1; Zen and Gauntlet are Later (Stage 10) | `reflex_arena.md` §7.4, §7.5 |
| B4 prefetches the whole 60-word batch | Rolling 30-word batches, next fetch at 15 remaining; media preloaded 5–8 words ahead (Later) | `reflex_arena.md` §7.1 |
| `vocabulary.char_length` | Replaced by `grapheme_count` (display, filters) and `effort_units` (scoring). Adds `pos`, `context_hint`; word identity needs a stable ID (basis disputed inside the doc, see §5) | `reflex_arena.md` §2–3, §14 #21 |
| B5 telemetry feeds FSRS and Track A's queue | **Later.** V1 logs per-word results and computes nothing from them | `reflex_arena.md` §1.1, §6; #40 |
| Closed / "Learned & Unlocked" pool | **Later**, "once Track A exists"; V1 pool accepts only `open` | `reflex_arena.md` §1.1; #2 |
| C2 public "Most Improved" tab | Cut. Progress lives on a private Profile/Stats dashboard, itself **Later** | `reflex_arena.md` §9.2 |
| C2 anti-cheat: `score × 250ms ≤ duration` | Replaced by a server-side `sprint_session` and a four-call contract (`/start`, `/begin`, `/next-batch`, `/submit`) with owner, replay, two-sided time window, issued-word, answer, time-budget and speed-ceiling checks | `reflex_arena.md` §8 |
| Ranked score = words solved | `Net Score` from solved effort units × typing accuracy minus skip penalties, with a defined tie-break chain | `reflex_arena.md` §5 |
| Build order: Track B core before Track A core | Replaced by two lanes sharing one stage (§7). Track B's first two stages are client-only and need no backend at all | Spanish pilot §1 |
| Track A is available on any viewport | Track A hard-blocks mobile for V1. Track B's V1 is physical keyboard only; its OS-keyboard path is Stage 7. Unreconciled | `track-a/…design.md` F5 |
| GenAI model/hosting choice | Still deferred; the swappable `LLM_PROVIDER` boundary is settled | `architecture.md`; origin §4 |

---

## 4. Feature set

Each row keeps the origin feature and adds only what later documents changed or exposed. Post-V1 "enterprise" upgrades in the origin table stay post-V1 and are not repeated.

### Track A

| ID | Feature | V1 behaviour | Updated notes |
| :--- | :--- | :--- | :--- |
| A1 | Onboarding and Script Primer | 10-question placement sets the starting frequency rank; interactive alphabet grids with pre-generated audio | The starting rank has no column yet (§5, G1) |
| A2 | Focus Tracks and Smart Queue | Four Focus Tracks; session = 40% due + 30% slow-reflex + 30% fresh, via `py-fsrs` | The slow-reflex slice is fed by Track B struggling detection, which is Later, so it is **empty for all of V1**; the fallback rule is undecided (design doc O3). Focus Track has no column yet |
| A3 | Dual-coded Learn Batches | 5–8 words with script, reading, 0.75x/1.0x audio, sentence, image for `is_visualizable` words | Audio and images may be empty at first (placeholder-content rule, Track A Q57) |
| A4 | Sentence Jumbler | Chunked Tatoeba sentences containing studied words | Needs a word↔sentence link that does not exist (G2) |
| A5 | Cloze Reader | Masked target words, POS- and length-matched distractors or typing | Same link (G2); distractors use `pos` and `grapheme_count` |
| A6 | Pronunciation Studio | Browser `SpeechRecognition`, Levenshtein/phonetic score | Whether it updates FSRS is undecided (O4) |
| A7 | Lyric and Text Lab | `.mp3` or pasted text to 8–12 words, 2–4 notes, 5 cloze questions; 3 bundled sample songs | Asynchronous via events; never blocks a request. "Push to Reflex Arena" is not in Track B's current docs |
| A8 | Daily Culture Drill | Per-locale cron, 3 difficulty variants, 15-question pool (10 served), 30-day non-repeat log | Pre-seeded rows keep demos from stalling on external APIs |

Track A constraints that apply to every A-feature (from [`track-a/track_a_initial_proposal.md`](track-a/track_a_initial_proposal.md)): functional over polished; no streak-guilt or loss-framed copy; no mid-exercise resume; desktop-only with a hard block; accessibility out of V1; English-only content that must not hard-code a single language into layout or architecture; ES2023 build target; no hard runtime dependency on a live LLM.

### Track B

Specified in [`reflex_arena.md`](reflex_arena.md) with its own **[V1]** / **[Later]** labels; not restated. The mechanics that shape the data model are `effort_units` scoring (§2), `context_hint` (§3), `Net Score` and the skip penalty (§5), struggling-word detection (§6, Later), batches (§7), and the wire contract (§8).

### Track C

| ID | Feature | V1 behaviour | Updated notes |
| :--- | :--- | :--- | :--- |
| C1 | Accounts | Email/password with sessions, verification, reset, deactivation (shipped) | Verification is soft-gated; Ranked leaderboard submission is the first route that needs it |
| C2 | Ranked leaderboards | One page for Spanish, one preset (`60s Standard`, Text-only) in V1; ten pages as languages arrive | This is Track B Stage 5. Custom configs are Unranked |
| C3 | Public decks | `is_public` plus upvote counter on Lyric/culture decks | Comes with Track A's Lyric Lab. Upvotes would be written by `Social` to a table `Immersion` owns; ownership needs a rule |

---

## 5. Data model

The origin draft's 10 tables, updated. "Owner" is the module that should write the table. **[V1]** / **[Later]** are Track B's labels.

| Table | Owner | Changes since origin |
| :--- | :--- | :--- |
| `profiles` | `Identity` | FK to `user`. Adds a public display name (#35, before Track B Stage 5); `ja_input_mode` with Stage 6; `longest_streak` with the **[Later]** dashboard |
| `languages` | `Content` | none |
| `vocabulary` | `Content` | `char_length` → `grapheme_count` + `effort_units`; adds `pos`, `context_hint`; stable ID (see below) |
| `word_images` | `Content` | none; images are **[Later — Stage 8]** for Track B |
| `sentences` | `Content` | none |
| `user_word_progress` | `Immersion` | none to columns; once a cross-track flow exists, write access goes only through `Immersion`'s public functions (design doc §5.2). `avg_reflex_ms` is origin-draft only: `reflex_arena.md` does not write it |
| `sprint_session` *(new, **[V1, Stage 4]**)* | `ReflexArena` | `session_id`, owner, mode, duration, language, pool version, `begin_at`; issued word ids with batch index |
| `sprint_runs` | `ReflexArena` | Append-only; **per-word log stored in V1** (`word_id`, `typed_answer`, `reaction_ms`, `deleted_units`, `is_skipped`) plus `input_method`; storage form (JSONB vs child table) open at Track B Stage 4; indexed on `(user_id, language_code, created_at DESC)` |
| `user_modality_baselines` *(new, **[Later]**)* | `ReflexArena` | Optional cache `(user_id, language_code, modality, rolling_median_ms_per_unit, sample_count, updated_at)` |
| `user_custom_decks` | `Immersion` | none |
| `daily_culture_drills` | `Content` | none |
| `daily_topic_history` | `Content` | none |

**Stable word ID.** Both tracks key on it: Track B's per-word log and Track A's `user_word_progress` rows. `reflex_arena.md` gives two bases: §3.1 `(language_code, target_word, reading, sense_tag)` and decision #21 UUIDv5 of language + lemma + part of speech + sense, with a frozen `pool_version = 1` (awaiting confirmation). One must be chosen before the first seed (design doc O8).

**Gaps the proposals expose** (evidence in `track-a/track_a_functional_oriented_design.md` §9). Each needs a decision before the dependent stage:

- **G1** — per-user, per-language Track A state: placement rank and Focus Track.
- **G2** — a word↔sentence link so A4 and A5 can find sentences containing a given word.
- **G3** — Track B's per-word log is stored in V1, but its form decides how cheaply Track A can later read struggling history (design doc O6).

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
    Arena -.->|"Later: public functions"| Immersion
    Immersion -.->|"Later: public functions"| Arena
    Social -->|"reads"| Arena
    Immersion --> Identity
    Arena --> Identity
    Social --> Identity
```

Rule from `architecture.md`: a module depends on another's public interface, never its internals. The `Immersion` ↔ `ReflexArena` pair is the only two-way dependency, and it is dotted because **Track B's V1 makes no call into `Immersion` and `Immersion` makes none into it**. The six future flows and the functions that carry them are in [`track-a/track_a_functional_oriented_design.md`](track-a/track_a_functional_oriented_design.md) §5.2 and §7. `Social` reading `sprint_runs` is a one-way read of a table `ReflexArena` owns, and should go through a function for the same reason.

---

## 7. Proposed stage ladder

Two lanes plus one shared stage. Each stage is small enough to ship and revert alone and ends in a test that can fail. Before any stage starts, rerun the baseline (Axiom 6). Stages are not estimated in days: the Track A calendar window in `track-a/track_a_initial_proposal.md` §2 is a constraint, not an effort estimate, and there is no velocity data yet.

**How settled each stage is** (the "Firmness" column):

- **Firm** — specified in full, with a falsifiable question and tests. Only **TB-1 and TB-2** are in this state.
- **Proposed defaults** — specified, but defaults still await confirmation. TB-3.
- **Queued** — named, with open questions listed per stage in Track B's decision register. These will change when they become `next`, and should not be read as commitments.
- **Proposed** — this document's own suggestion for Track A; nobody has committed to it.

### Track B lane (source of truth: the Spanish pilot ladder; one line each here)

| Stage | Scope | Firmness | Blocked by |
| :-: | :--- | :--- | :--- |
| TB-1 | Engine core, client-only: Spanish layout, input engine, grading, `effort_units`, `scoreRun` | **Firm** | nothing |
| TB-2 | Sprint loop UI, client-only: lobby, timer, skip, hidden-tab rule, on-screen keyboard, results with skipped-word review | **Firm** | TB-1 |
| TB-3 | Words and balanced batches (backend): Spanish Top-2,000 seed, stable word IDs, stratified batches. **Also the shared Spanish seed for Track A** | Proposed defaults | #20, 21, 22, 28, 40, 48 awaiting confirmation; design doc O8, O10 |
| TB-4 | Sessions and submit: `/start`, `/begin`, `/next-batch`, `/submit` and the §8.1 checks | Queued | TB-3; shared `current_user` export with Identity (#43); per-word log form (O6) |
| TB-5 | Leaderboard: Ranked `60s Standard`, best run per user, soft email gate | Queued | TB-4; #27, 34, 35, 36 |
| TB-6 to TB-12 | Japanese; OS keyboard; Image; Audio; Zen + Gauntlet; customizer; more languages | Queued | per-stage questions in `reflex_arena.md` §14 |
| (backlog) | Closed pool, struggling detection, FSRS write-back, Profile dashboard, Arithmetic | Later, **not staged** | Track A learning state (TA-3 at least) |

### Track A lane (proposed)

| Stage | Scope | Question it answers | Exit test | Firmness | Blocked by |
| :-: | :--- | :--- | :--- | :-: | :--- |
| TA-1 | Scheduling core, pure Python, no DB or HTTP: `py-fsrs` wrapper, `assemble_queue` with an explicit empty-slow-slice rule, and the grading rule | With the slow slice empty, does the queue builder still produce a sensible session, and does a review move `due_at` as FSRS says? | Table-driven pytest covering the mix, the empty-slice fallback, and NFC/case/accent grading | Proposed | **Assumed default to confirm** for O3; O9 decides where grading lives |
| TA-2 | Immersion state: `user_word_progress` and per-user, per-language state (G1) | Do learning rows survive a re-seed of the vocabulary? | Seed the language twice; every `user_word_progress` row still points at an existing word | Proposed | TB-3 (stable IDs, O8); G1 |
| TA-3 | Core loop, A2 + A3 on seeded Spanish (API + UI) | Can a new learner go from an unknown word to a scheduled review? | End-to-end: a seeded user completes a batch and `due_at` moves | Proposed | TA-1, TA-2; Identity `current_user` export (#43); O3 |
| TA-4 | Sentence exercises, A4 + A5 | Can sentence exercises use studied words? | A jumbled and a cloze exercise are generated for a studied word and graded under NFC | Proposed | TA-3; G2 |
| TA-5 | A1 placement and A6 Pronunciation | Can a learner be placed and practise speaking? | Placement sets a rank that A2 uses | Proposed | TA-3; G1; O4 |
| TA-6 | GenAI: `LLM_PROVIDER` adapter, A7, A8, grammar card | Do async jobs stay off the request path and survive redelivery? | Duplicate delivery of one job inserts one deck; the request path has no LLM call | Proposed | TB-3 seed; job delivery semantics (`pre_implementation_decisions.md` §6) |
| TA-7 | **First cross-track flow:** `Immersion` public interface plus `add_to_study_deck` from the Arena's skipped-word review | Can Track B call into Track A through a function only? | A skipped word added from the Arena results screen appears as New in A2's fresh pool; a Ranked run changes nothing | Proposed | TA-3, TB-2; O1 |
| TA-8 | Closed pool and telemetry (flows 1, 3, 4, 6 of the design doc) | Does reflex telemetry change what Track A schedules? | A struggled word appears in a later A2 slow slice; Ranked and Arithmetic runs change nothing | **Not staged** — Track B has not staged its side | TA-7; Track B's Later work staged; O2, O5, O6 |

**Reading the ladder.** TB-1, TB-2 and TA-1 touch no shared state and no undecided contract beyond the assumed default in TA-1. After that, the lanes meet only at the shared seed (TB-3) and, much later, at TA-7. Which lane runs as the single next stage is a sequencing choice for the two track owners, not a technical constraint.

---

## 8. Check against the question in §0

- **Lane structure holds.** Track B's TB-1 and TB-2 need no backend, so nothing in the Track A lane blocks them. TB-3 is the only stage both lanes need (the Spanish vocabulary seed). The first stage where one lane calls into the other is TA-7, which needs TA-3 and TB-2 to exist and decision O1.
- **Stages with a runnable exit test and no open decision ahead of them:** TB-1, then TB-2 (both Firm), and TA-1 provided the empty-slow-slice rule in O3 is confirmed or its assumed default accepted.
- **Everything else waits on a named decision.** TB-3 on #20, 21, 22, 28, 40, 48 and the word-ID basis (O8); TB-4 on the Identity export and per-word log form (O6); TB-5 on #27, 34, 35, 36; TA-2 on TB-3 and G1; TA-4 on G2; TA-5 on G1 and O4; TA-6 on job delivery semantics; TA-7 on O1; TA-8 on Track B's own Later work.

So the answer is **yes for the lane structure, and only three stages are free of open decisions** (TB-1, TB-2, TA-1). The two decisions that unblock the most are O8 (word-ID basis, which gates the shared seed) and O3 (empty slow slice, which gates the Track A core loop).

This is a plan checked against documents. It says nothing about effort or whether the stages are the right size, and everything beyond TB-2 on the Track B side is the part most likely to change. TB-1 and TA-1 are the first runnable experiments, and the first things that can contradict this document.

---

## 9. Open decisions that gate this proposal

| Decision | Where it lives | Needed by |
| :--- | :--- | :--- |
| Stable word-ID basis: `(language_code, target_word, reading, sense_tag)` or UUIDv5 of language + lemma + part of speech + sense | design doc O8; `reflex_arena.md` §3.1 vs #21 | TB-3, TA-2 |
| Spanish seed ownership and column set shared by both tracks | design doc O10; `reflex_arena.md` #28 | TB-3 |
| Where the slow-reflex slice's empty slots go | design doc O3 | TA-1, TA-3 |
| Where shared grading and parity vectors live | design doc O9 | TA-1 |
| Per-word sprint log form (JSONB vs child table) | design doc O6; `reflex_arena.md` §14 Stage 4 | TB-4 |
| Who owns `user_word_progress` writes | design doc O1 | TA-7 |
| Placement rank, Focus Track and word↔sentence storage | G1, G2 above | TA-2, TA-4 |
| Whether Pronunciation Studio updates FSRS | design doc O4 | TA-5 |
| What "studied" means; how reflex telemetry becomes an FSRS rating | design doc O2, O5 | TA-8 |
| One mobile policy for the app | design doc O7 / F5 | Track B Stage 7 |
| Named shared `current_user` export with Identity | `reflex_arena.md` #43 | TB-4, TA-3 |
| Render cold-start vs the "open and sprint" loop | `pre_implementation_decisions.md` §3 | Before the first demo |
| GenAI output review before content goes live | `pre_implementation_decisions.md` §8 | TA-6 |
| Leaderboard timeframe (All-Time only, or add Weekly) | `reflex_arena.md` #27 | TB-5 |
