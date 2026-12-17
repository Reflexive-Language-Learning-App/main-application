# Track A (Immersion) — V1 Approach

> **Status:** Proposal. Stages TA-1 and TA-2 are committed to the build ladder [`../../Implementation/Track A — Initial Implementation, Core Loop.md`](../../Implementation/Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md); TA-3 to TA-8 are proposed and will change when they become `next`.
> **Location:** `Documentation/Proposal/track-a-v1-approach/track_a_v1_approach.md`
> **Related Docs:** [`../reflex_arena.md`](../reflex_arena.md) (Track B), [`../../Foundational/project_axioms.md`](../../Foundational/project_axioms.md), [`../../Foundational/architecture.md`](../../Foundational/architecture.md), [`../../Foundational/tech_stack.md`](../../Foundational/tech_stack.md), [`../../Foundational/design-notes.md`](../../Foundational/design-notes.md) (Identity & Auth), [`../pre_implementation_decisions.md`](../pre_implementation_decisions.md), [`../../Foundational/initial Idea.md`](../../Foundational/initial%20Idea.md) (origin draft, reference only)
> **Labels:** **[V1]** ships in the first release · **[Later]** designed but deliberately not in V1 · **[Cut]** rejected. Decision status for every question is in [§9](#9-decision-register).
> **Numbering:** section numbers in this doc are fixed; new material is added at the end of a section or as a new last section, never by renumbering.

---

## 1. Purpose, Ownership and Guardrails

### 1.1 What Track A is for
Track A is where learning happens: it takes a learner from an unknown word, through structured exercises, to **short-horizon recall — retention across roughly 1–2 days**. In doing so it produces the learning state (which words are known, due, or new) that Track B (Reflex Arena) can later build on. The relationship is deliberately asymmetric: Track A should be good enough that nothing feels missing, so that Track B — the product's differentiating feature — is not undermined by a hollow foundation.

Track A is **not a linear curriculum** ("chapter 0, chapter 1…"). It is goal-based: a learner picks a **Focus Track** — *Core Survival*, *Fluency & News*, *Culture & Media*, *Mastery & Native Speed* — and a spaced-repetition (FSRS) queue decides what to study next. Within a session the interface minimises distraction (no engagement mechanics for their own sake).

The target user has sustained resolve (travel, long-term interest, or a student using it alongside a course). It is not designed for near-zero-commitment or absolute-beginner "spoon-fed" use; any later simplification for that audience must be opt-in.

### 1.2 Ownership, timeline, licence
- **Ownership:** the two tracks are built by different people, so the one seam needing explicit joint agreement is the Track A ↔ Track B data contract (§7).
- **Timeline:** a hard MVP deadline of **20 days starting from Identity & Auth's completion** (graduated on 2026-12-11, so about the end of December). This is a constraint, **not an effort estimate** — this proposal gives no day counts, because there is no velocity data until TA-1 ships.
- **Licence:** intended to be open source; Apache 2.0 is the current leaning and is **not final**, pending the collaborator's input.
- **Definition of done (qualitative, deliberately unpinned):** Track A is done for V1 when it is good enough that Track B can genuinely shine because of it.

### 1.3 Hard constraints (apply to every A-feature)
| Constraint | Rule |
| :--- | :--- |
| Platform | **Desktop-only with a hard block and a notice** on mobile — not a soft "best on desktop" banner |
| Polish | Functional over polished; off-the-shelf UI components (shadcn-vue / Reka UI) preferred over custom interaction work; no existing design system to inherit |
| Tone | **No streak-guilt, no loss-framed or guilt copy, no mascot "begging".** Notifications, empty states and error states stay honest and gentle. Milestone congratulation for sustained use is allowed if non-manipulative |
| Sessions | **No mid-exercise resume** — rejected on design grounds, not just for time |
| Accessibility | Acknowledged as important, **out of V1** (flagged as a gap, not glossed over) |
| Content language | **English-only content for V1, but no single language may be hard-coded** into layout or architecture |
| Build target | Baseline widely available (~ES2023) |
| Runtime | **No hard runtime dependency on a live LLM.** GenAI stays in asynchronous jobs behind a swappable `LLM_PROVIDER` adapter, never on the request path |
| Dev-time content | Placeholder content (audio, images) until backend, frontend, DB and tests exist; real content fills in later, in phases |
| Content QA | Manual human review (the team can cross-check about four languages, plus Spanish via a friend of the collaborator); no formal compliance research |
| Privacy | A dedicated privacy feature set is out of V1; sensible baselines still apply (same stance as the shipped auth work) |

### 1.4 Intentional cuts that stay cut
No exam-pass-readiness claims (progress is shown as frequency-coverage tiers: Core 500, Everyday 1,500, Fluent 3,500, Native 8,000+); no live LLM dictionary lookups; no voice mode inside timed sprints; no live chat; bring-your-own-key deferred; no public "Most Improved" leaderboard.

---

## 2. V1 Scope at a Glance

Each origin feature is kept; none is cut. V1 builds the **core loop first (A2 + A3)** and the rest after. Post-V1 "enterprise" upgrades are listed only so they are not forgotten; they are not specified here.

| ID | Feature | V1 behaviour | Stage | Post-V1 upgrade (not specified) |
| :--- | :--- | :--- | :--- | :--- |
| A1 | Onboarding and Script Primer | 10-question adaptive placement check sets the starting frequency rank; interactive alphabet / kana / hangul / varnamala grids with pre-generated `edge-tts` clips (~5 KB each) | TA-5 | Canvas handwriting and stroke-order recognition; IRT placement |
| A2 | Focus Tracks and FSRS Smart Queue | Four Focus Tracks; a session is **40% due reviews + 30% slow-reflex words + 30% fresh words**, scheduled with `py-fsrs`. The slow-reflex slice is **empty for all of V1** (§4.1) | TA-1 to TA-3 | Per-user FSRS parameter optimizer; offline-first sync |
| A3 | Dual-coded Learn Batches | 5–8 new words per batch: script, reading/romanization, `0.75x` / `1.0x` audio, an example sentence, and an image for `is_visualizable` words. Audio and images may be empty at first | TA-3 | Morphological and radical breakdown |
| A4 | Sentence Jumbler | Reorder chunks of a Tatoeba sentence (4–8 words) containing a studied word; the order is validated | TA-4 | Dependency-tree chunking; user-imported sentences; several valid orders |
| A5 | Cloze Reader | Mask a target word in a sentence or snippet; POS- and length-matched distractors, or typing | TA-4 | Graded Reading Engine |
| A6 | Pronunciation Studio | Browser `SpeechRecognition` plus Levenshtein / phonetic similarity; isolated from timed sprints | TA-5 | Phoneme-level scoring |
| A7 | Lyric and Text Lab | `.mp3` (transcribed with `faster-whisper`) or pasted text → 8–12 words, 2–4 cultural notes, 5 cloze questions; 3 bundled sample songs; asynchronous. "Push to Reflex Arena" is **[Later]** (§7, flow 2) | TA-6 | Vocal-stem separation; URL ingestion with synced lyrics |
| A8 | Daily Regional News and Culture Micro-Drill | A daily per-locale cron builds 3 difficulty variants and a 15-question pool (10 served), with a 30-day non-repeat log; pre-seeded rows keep demos from stalling on external APIs | TA-6 | Vector-search news recommender |

**Language scope.** V1 is **Spanish only**. The origin draft's second tier (25+ lazily seeded languages, Track A only) is **[Later]**.

---

## 3. What Changed Since the Origin Draft

| Origin draft says | Current position |
| :--- | :--- |
| Next.js + React; Supabase Auth and Postgres | Vue 3 + TypeScript + Vite PWA, Pinia, Vue Router, Tailwind; `fastapi-users` sessions (shipped); Neon Postgres in the cloud, local Postgres for dev and tests |
| Build order: Track B core, then all of Track A as one milestone | Two lanes sharing one stage (the Spanish vocabulary seed). Track A's core loop (A2, A3) first; the rest after |
| 10 Tier-1 languages seeded together, plus 25+ lazy Tier-2 | One language at a time: Spanish first; the rest as data later |
| Track A on any viewport | Desktop-only hard block (§1.3) |
| A2's slow-reflex 30% slice fed by Track B telemetry | Track B's telemetry-to-FSRS and struggling detection are **[Later]**, so the slice is **empty for all of V1**; the fallback rule is settled in §4.1 |
| `profiles.id` references the auth vendor's user table | References the `user` table; `profiles` is not built yet (§5) |
| `vocabulary.char_length` | Replaced by `grapheme_count` and `effort_units`; adds `pos`, `context_hint`; word identity uses a stable ID (§5) |
| Google OAuth + email, guest mode | Email/password shipped (verification emails over SMTP); GitHub OAuth, guest mode and rate limiting are out of V1 |
| Per-user per-language state undefined | `user_language_state` (§5) |
| GenAI model and hosting | Still deferred; the swappable `LLM_PROVIDER` boundary is settled |

---

## 4. How a Learning Session Works

### 4.1 Composition **[V1]**
A session has **20 items**. The ideal mix is 8 due reviews, 6 slow-reflex words and 6 fresh words (40/30/30, rounded by largest remainder, ties to due reviews). Because the slow-reflex slice is empty in V1, its quota is handed on. The approved default is "due reviews first, then fresh words, capped at one learn batch"; the four steps below are its precise form.

1. Slow-reflex words taken = those available, up to 6 (none in V1). Any shortfall is freed.
2. **Due reviews taken** = those available, up to `8 + freed` (14 in V1).
3. **Fresh words taken** = those available, up to **8 (one learn batch)** and up to the 20 slots remaining.
4. If slots remain because no fresh words are available, top up with more due reviews.

A short session is better than a padded one. *Steps 1 and 4 (how freed slots flow, and the top-up) are my formalisation of the approved default, not separately approved — confirm them in TA-1.* Worked examples with V1 inputs (slow slice empty):

| Due available | Fresh available | Session |
| :-: | :-: | :--- |
| 20 | 20 | 14 due + 6 fresh = 20 |
| 10 | 20 | 10 due + 8 fresh = 18 |
| 5 | 20 | 5 due + 8 fresh = 13 |
| 0 | 30 | 8 fresh (a new learner's first session) |
| 30 | 0 | 20 due (top-up) |

**Order:** reviews first, then the learn batch. Due reviews: most overdue first. Slow-reflex words (later): worst first. Fresh words: most common (lowest frequency rank) first.

### 4.2 Scheduler configuration **[V1]**
`py-fsrs`, pinned to **`>=6,<7`** (the repo's `>=2.0` is too loose; the API differs between majors). Library defaults for V1, kept in one config place: 0.9 desired retention, learning steps 1 min and 10 min, relearning step 10 min, fuzzing **off in tests only**. Observed with `py-fsrs` 6.3.4 and defaults, for a brand-new card:

| Rating | Next due | State |
| :--- | :--- | :--- |
| Again | 1 minute | Learning |
| Hard | 5.5 minutes | Learning |
| Good | 10 minutes | Learning |
| Easy | about 6 days | Review |

A second *Good* at the due time moves a card to Review with about 2 days. With the short-term steps switched off, Again / Good / Easy return in 1 / 2 / 8 days. Tuning the parameters is post-V1 (the per-user optimizer).

### 4.3 Answer checking **[V1]**
Answers are compared after Unicode `NFC` normalisation and lowercasing (`str.lower()`, deliberately not `casefold()`, so it matches the browser), accents strict, with no trimming. A word may list several accepted variants. This is the same rule Track B uses for Spanish, so it lives once, in a shared non-domain location (`app/core/`, proposed `answer_rules.py`) consumed by both tracks' servers, and is tested against Track B's grading cases ([`../reflex_arena.md`](../reflex_arena.md) §10.4).

### 4.4 How an answer becomes a rating **[open]**
FSRS needs one of Again / Hard / Good / Easy per review. How a Track A exercise answer maps onto that is **not decided anywhere** and is raised when TA-3 becomes `next`. (How *reflex-sprint* telemetry would map is a different, later question — O5, §7.)

---

## 5. Data Model (V1)

"Owner" is the module that should write the table. Columns are listed only where decided.

| Table | Owner | Status | Notes |
| :--- | :--- | :--- | :--- |
| `user` | `Identity` | **Built** | `fastapi-users` table; UUID `id` |
| `profiles` | `Identity` | **Not built** | Needs a public display name before the leaderboard (Track B #35). V1 Track A needs neither `native_language` (English assumed) nor `active_target_locale` (single language) |
| `vocabulary` | `Content` | **Created by Reflex Arena Stage 3** | Track A is a consumer. Arena's V1 columns: `id`, `language_code`, `target_word`, `reading`, `sense_tag`, `pos`, `primary_english_gloss`, `context_hint`, `accepted_answers`, `grapheme_count`, `effort_units`, `frequency_rank`, `source`. Track A later adds `is_visualizable` and `audio_url` |
| `user_word_progress` | `Immersion` | **TA-2** | One row per learner and word. The library's card fields as separate columns: `state`, `step`, `stability`, `difficulty`, `due`, `last_review`; unique `(user_id, word_id)`; index `(user_id, due)`. **Omitted for now:** `avg_reflex_ms` (nothing writes it in V1) and `last_seen_image_ids` (needed only for image rotation) |
| `review_logs` | `Immersion` | **TA-2** | Append-only: learner, word, rating, review time. History cannot be recreated later, and the post-V1 optimizer needs it |
| `user_language_state` | `Immersion` | **TA-2** | `(user_id, language_code)` key; `placement_rank` (defaults to the start) and `focus_track` (empty until placement, TA-5) |
| `sentences` | `Content` | Proposed | `target_sentence`, `chunks_json`, `cached_grammar_note`. **No link to `vocabulary` yet (G2), and no stage seeds it** (§9) |
| `word_images` | `Content` | Proposed | Images only for `is_visualizable` words |
| `user_custom_decks` | `Immersion` | Proposed (TA-6) | `extracted_vocab_ids`, `cultural_notes_json`, `quiz_json`, `is_public` |
| `daily_culture_drills`, `daily_topic_history` | `Content` | Proposed (TA-6) | Written by a cron worker |

**Stable word ID (settled, shared with Track B).** The ID is a UUIDv5 over `(language_code, target_word, reading, sense_tag)` with `sense_tag = "{pos}.{n}"` (reading empty for Spanish). Re-seeding therefore never changes an ID, so progress rows survive. A corrected spelling creates a new entry.

**Rules.** Every table is created by an Alembic migration on one linear history; Arena Stage 3 creates `vocabulary` first and Track A's migrations build on it. User-owned rows have **no cascade on user deletion until hard delete exists**. The same 2,000-word seed (content-word lemmas only) serves both tracks in V1.

---

## 6. Module Map and Rules

`Immersion` owns Track A. It depends on `Content` (words, sentences, media) and `Identity` (users). A module depends only on another's **public interface**, never its internals. The `Immersion` ↔ `ReflexArena` pair is the only two-way dependency and it is **empty in V1**: neither module calls the other. The six later calls are plain functions of `Immersion` (§7), so no flow needs shared-table access.

Code inside `Immersion` follows function-oriented vertical slices. TA-1's code is pure functions with no database, HTTP or library state leaking out.

---

## 7. The Track A ↔ Track B Boundary: Six Flows

All six are **[Later]**; **Track B's V1 touches none of them**. The Arena's own positions on each are in [`../reflex_arena.md`](../reflex_arena.md) §15 and are the single home for them; this section defines the flows.

| # | Flow | Direction | Proposed function | Contract defined? |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Studied pool ("Learned & Unlocked" Closed pool) | A → B | `get_studied_pool(user_id, language_code)` | **No** — "unlocked" is never defined (O2) |
| 2 | Custom-deck pool (A7's "Push to Reflex Arena") | A → B | `get_custom_deck_pool(user_id, deck_id)` | Track A side yes (a list of word IDs); Arena positions it as Later with an extensible `pool` parameter |
| 3 | Review telemetry becomes an FSRS rating | B → A | `record_review_outcome(user_id, word_id, outcome)` | **No** — nothing maps reaction time, deletions and skips onto Again / Hard / Good / Easy (O5) |
| 4 | Per-word reflex speed and struggle flag | B → A | `record_reflex_stats(user_id, word_id, ms_per_unit, is_struggling)` | Partly — `is_struggling` has no column |
| 5 | "Add to Study Deck" from the skipped-word review | B → A | `add_to_study_deck(user_id, word_id)` | **Yes** — creates a New-state row; the first flow to build (TA-7) |
| 6 | Slow-reflex words feed the queue | B → A (read back) | `get_slow_reflex_words(user_id, language_code, limit)` | Partly — "slow" is only the rolling-median rule |

Two mode rules from Track B constrain the flows once they exist: **Arithmetic never touches Track A**, and **Ranked never alters FSRS or word selection**. Flows 3 and 4 fire only for Unranked-Closed and Zen-Closed pools, and for Open pools only after the opt-in in flow 5.

**Settled by the Arena's decisions:** Track B stores the full per-word sprint log in V1 as JSONB (`sprint_runs.word_log`), so struggling history can be computed retroactively and flows 4 and 6 are a query, not a scan; the word-ID basis above; the Arena's preference that any write to `user_word_progress` goes through `Immersion`'s public functions (agreement from Track A still needed, O1).

---

## 8. Stage Ladder

Each stage is small enough to ship and revert alone and ends in a test that can fail; rerun the baseline before each one (Axiom 6). One stage is `current` at a time. **Firmness:** *Settled* = specified with decisions made; *Proposed* = this document's suggestion, nobody has committed to it.

| Stage | What it builds, in plain terms | Question it answers | Exit test | Firmness | Blocked by |
| :-: | :--- | :--- | :--- | :-: | :--- |
| **TA-1** | The scheduling "brain", with no database, endpoints or screens: a review function around `py-fsrs`, the session builder (§4.1) and the answer-checking rule | Given the rules, does the builder produce the expected session in every case, and does a review move `due` exactly as the library says? | Table-driven `pytest` over the mix, the empty-slice fallback, ordering, library results and grading | **Settled** | nothing |
| **TA-2** | The "memory": `user_word_progress`, `review_logs` and `user_language_state` plus the functions that save a review, list due words, list unseen words and read language state | Do learning rows survive a re-seed of the vocabulary? | Re-run the seed; every progress row still points at an existing word | **Settled** | **Reflex Arena Stage 3** (the `vocabulary` table and the shared word-ID function) |
| TA-3 | The core loop (A2 + A3): learn batches and review sessions end to end, API plus UI | Can a new learner go from an unknown word to a scheduled review? | A seeded user completes a batch and `due` moves | Proposed | TA-1, TA-2; shared `current_user` export (Track B #43); §4.4 |
| TA-4 | Sentence exercises (A4 Jumbler, A5 Cloze) | Can sentence exercises use studied words? | A jumbled and a cloze exercise are generated for a studied word and graded | Proposed | TA-3; G2 |
| TA-5 | Placement (A1) and Pronunciation (A6) | Can a learner be placed and practise speaking? | Placement sets a rank that A2 uses | Proposed | TA-3; O4 |
| TA-6 | GenAI jobs (`LLM_PROVIDER` adapter), A7, A8, grammar card | Do asynchronous jobs stay off the request path and survive redelivery? | Duplicate delivery of one job inserts one deck; the request path has no LLM call | Proposed | Arena Stage 3 seed; job-delivery semantics; GenAI output review |
| TA-7 | **First cross-track flow:** the public interface plus `add_to_study_deck` from the Arena's skipped-word review | Can Track B call Track A through a function only? | A skipped word added from the Arena results screen appears as New in the fresh pool; a Ranked run changes nothing | Proposed | TA-3; Arena Stage 2; O1 |
| TA-8 | Closed pool and telemetry (flows 1, 3, 4, 6) | Does reflex telemetry change what Track A schedules? | A struggled word appears in a later slow slice; Ranked and Arithmetic runs change nothing | **Not staged** | TA-7; Track B's Later work staged; O2, O5 |

**TA-2 waits for Reflex Arena Stage 3.** It needs the `vocabulary` table and the shared word-ID function that Stage 3 creates; whichever lane lands the `vocabulary` migration first lets the other proceed. **TA-1 does not wait for anything** and can run in parallel with Arena Stages 1–2.

The lanes meet at the shared seed (Arena Stage 3) and, much later, at TA-7. Which lane runs as the next stage is a sequencing choice for the two owners, not a technical constraint.

---

## 9. Decision Register

Statuses: **Settled** · **Open** (to decide when its stage becomes `next`). Items marked *(Arena)* were decided in the Reflex Arena proposal's register.

### 9.1 Settled
| Item | Decision |
| :--- | :--- |
| Empty slow-reflex slice | Quota goes to due reviews first, then fresh; nothing due → fresh only (§4.1) |
| Session size and new-word cap | 20 items; at most 8 fresh; largest-remainder rounding, ties to due |
| Session order | Reviews first, then the learn batch; due most-overdue first, fresh most-common first |
| FSRS configuration | Library defaults in one config place; fuzzing off in tests; version pinned `>=6,<7` |
| Shared answer-checking rule | One Python function in shared non-domain code (`app/core/`), tested against Track B's grading cases |
| TA-1 tests | Table-driven `pytest` approved |
| `user_word_progress` columns | The library's fields as separate columns, unique `(user_id, word_id)`, index `(user_id, due)`; `avg_reflex_ms` and `last_seen_image_ids` omitted for now |
| Review history | Minimal append-only `review_logs` now |
| Placement rank and Focus Track (G1) | `user_language_state`; `profiles` not built in TA-2 |
| V1 word pool | Same 2,000-word content-lemma seed as Track B; function words are a known gap to close later with a flag |
| Deactivated / deleted users | No cascade until hard delete exists *(Arena #36)* |
| Migration ownership | Arena Stage 3 creates `vocabulary`; Track A builds on it; `Content` owns it; one linear history |
| TA-2 tests | Seed-twice integrity, foreign keys, due-query order, the unique constraint, language-state defaults — approved |
| Word-ID basis | `(language_code, target_word, reading, sense_tag)`, UUIDv5, frozen pool version *(Arena #21)* |
| Per-word sprint log | JSONB `word_log` on `sprint_runs` *(Arena #50)* |
| V1 pool and language | Open pool only; English assumed; Spanish only *(Arena #2, #19)* |
| Cold start | Manual pre-warm before demos *(Arena #5)* |
| Email delivery | Verification and reset emails send over SMTP (Identity design notes) |

### 9.2 Open, by stage
| Stage | Open items |
| :-: | :--- |
| TA-3 | How an exercise answer becomes a rating (§4.4); a named shared `current_user` export with Identity (Track B #43); **A3 needs an example sentence per word, which needs a word-to-sentence link (G2) — or sentences must be empty placeholders at first** |
| TA-4 | **G2:** the word-to-sentence link, and which stage seeds `sentences` (none does today) |
| TA-5 | O4: does Pronunciation Studio update FSRS, and from what score |
| TA-6 | Job redelivery semantics; review of GenAI output before it goes live |
| TA-7 | O1: who writes `user_word_progress` (Arena prefers `Immersion`'s public functions; agreement needed) |
| TA-8 | O2: what "studied" means (for example, any word past the New state); O5: how reflex telemetry becomes an FSRS rating |
| Cross-cutting | O7: one mobile policy for the app (Track B plans an OS-keyboard path at its Stage 7; Track A hard-blocks mobile); the Track A lead's sign-off on the `vocabulary` schema before Arena Stage 3 starts; licence |
| Discovery items | Q39 (biggest hesitation before committing to a session); visual vocabulary and attention/measurement (the layers of the discovery conversation not yet answered); the data-contract freeze with the collaborator |

---

## 10. Known Limitations

- **A desk-check, not proven against code.** Re-run the boundary analysis once TA-1 and TA-3 exist; treat the function-call interface as proven only when Track B first calls it.
- **TA-3 to TA-8 are the likeliest part to change**; read them as direction, not commitment.
- **V1 teaches 2,000 content-word lemmas**: function words (`de`, `que`, `se`) are not taught yet, and the upper frequency-coverage tiers (Fluent 3,500, Native 8,000+) cannot be reached in V1.
- **The slow-reflex slice is empty**, so V1 sessions are only due reviews and fresh words.
- **Desktop-only; accessibility out of V1; content quality rests on manual review.**
- **No time estimates** for any stage, by design.
- **Sentences have no seed stage and no word link** (G2), which affects A3 as well as A4 and A5.

## 11. Post-V1 Upgrades (listed so they are not lost)
Per-user FSRS optimizer; offline-first sync; handwriting and stroke recognition; IRT placement; morphological breakdown; dependency-tree chunking and user-imported sentences; Graded Reading Engine; phoneme-level scoring; vocal-stem separation and URL ingestion; vector-search news recommender; the 25+ language second tier.
