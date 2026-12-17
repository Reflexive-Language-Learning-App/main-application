# Track A — Initial Implementation, Core Loop

Dec 16, 2026 · main

Target design: [`../Proposal/track-a-v1-approach/track_a_v1_approach.md`](../Proposal/track-a-v1-approach/track_a_v1_approach.md) — read it first; this doc does not repeat it. It records **what is being built, in what order, and how each stage is checked**, for Track A (the `Immersion` module). Stages TA-1 and TA-2 are specified in full here, because they are built from this document alone; TA-3 to TA-8 are queued and are detailed only when they become `next`.

> **TA-2 must wait for Reflex Arena Stage 3.** It needs the `vocabulary` table and the shared word-ID function that Stage 3 creates ([Reflex Arena ladder](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) §5). **TA-1 waits for nothing** and can be built now, in parallel with Reflex Arena Stages 1–2.

## 1. Scope and Decision

**Build Track A stage by stage, pure logic first, database second, screens last.** TA-1 is the scheduling "brain" as pure functions; TA-2 gives it a place to remember; only then does TA-3 add endpoints and screens. Each stage ends in a test that can fail, and no stage adds anything the next one does not need (Axiom 4).

**Why this order.** TA-1 has no dependency, so it starts immediately and gives the first real velocity data. TA-2 is blocked only by the vocabulary table, which both tracks need anyway, so it costs nothing to wait. Before TA-3, the open items listed in §5 must be decided.

## 2. Falsifiable Questions

Each stage is `done` only when its question is answered by a running check, not by reading the diff (`AGENTS.md`).

| Stage | Question |
|---|---|
| Ladder | Can a new learner go from an unknown word to a scheduled review, with learning state that survives a re-seed? |
| TA-1 | For a fixed set of cards and a fixed clock, does the session builder return exactly the expected word IDs in the expected order for every mix and empty-slice case, and does a review move `due` exactly as the library says? |
| TA-2 | After re-running the vocabulary seed, does every `user_word_progress` row still point at an existing word with an unchanged ID? |

## 3. TA-1 — Scheduling Core (pure Python, no database)

**What it builds.** Three small pieces of logic, with no database, endpoints, screens or network:
1. **A review function** — given a word's memory state, the learner's rating (Again / Hard / Good / Easy) and the current time, it returns the new state (including the next due time). It wraps the `py-fsrs` library so no other code touches the library directly.
2. **The session builder** — given the learner's due words, slow-reflex words and fresh words, it assembles one 20-item session using the settled rule.
3. **Answer checking** — the same normalise-then-compare rule Track B uses, placed where both tracks can share it.

**What you can see afterwards:** only passing tests. There is no app change.

**What it deliberately does not do:** read or write a database, expose endpoints, decide how an exercise answer becomes a rating (that is TA-3), derive ratings from Reflex Arena telemetry, or run placement.

### 3.1 Files
```text
Source-code/Backend/app/core/answer_rules.py                    shared, pure (no module imports)
Source-code/Backend/app/modules/immersion/scheduling/
  __init__.py
  review.py          Rating, CardState, ReviewLog, new_card, review
  queue.py           DueWord, SlowWord, FreshWord, SessionPlan, assemble_queue
Source-code/Tests/Backend/test_answer_rules.py                  (flat, like the existing tests)
Source-code/Tests/Backend/test_immersion_scheduling.py
Source-code/Backend/pyproject.toml                              only change: pin the library
```
The package list in `pyproject.toml` is `include = ["app*"]`, so new sub-packages are found as long as each has an `__init__.py`. **The only existing file you modify is `pyproject.toml`:** change `"fsrs>=2.0"` to `"fsrs>=6,<7"` (the API differs between major versions; this doc was checked against 6.3.4).

### 3.2 `answer_rules.py`
```python
def normalize_answer(text: str) -> str: ...     # NFC, then str.lower()
def is_correct(typed: str, accepted: Sequence[str]) -> bool: ...
```
Use `str.lower()`, **not** `casefold()` (it must match the browser's `toLocaleLowerCase`); no trimming; accents strict. Test cases (the Reflex Arena's `grading-cases.json` has 17; these are the representative ones — when that file is in the repo, add a test that reads it too):

| typed | accepted | correct |
|---|---|---|
| `Café` | `["café"]` | yes |
| `cafe` | `["café"]` | **no** (accent strict) |
| `CAFÉ` | `["café"]` | yes |
| `cafe\u0301` (decomposed) | `["café"]` | yes (NFC) |
| `año` | `["año"]` | yes |
| `anos` | `["años"]` | **no** |
| `carro` | `["coche", "carro", "auto"]` | yes |
| `` (empty) | `["a"]` | no |

### 3.3 `review.py`
```python
class Rating(IntEnum): AGAIN = 1; HARD = 2; GOOD = 3; EASY = 4

@dataclass(frozen=True)
class CardState:                      # the library's own card fields
    state: int                        # 1 Learning, 2 Review, 3 Relearning (the library's values)
    step: int | None
    stability: float | None
    difficulty: float | None
    due: datetime                     # timezone-aware, UTC
    last_review: datetime | None

@dataclass(frozen=True)
class ReviewLog:
    rating: Rating
    reviewed_at: datetime

def new_card(now: datetime) -> CardState: ...
def review(card: CardState, rating: Rating, now: datetime) -> tuple[CardState, ReviewLog]: ...
```
Convert to and from the library's `Card` inside `review`; the library never leaks out. Scheduler settings live in **one place** (module constants): desired retention `0.9`, learning steps 1 min and 10 min, relearning step 10 min, fuzzing **on** in production code and **off** in tests (make it a parameter of the internal scheduler factory). `now` is always passed in, never read from the clock.

Observed with `py-fsrs` 6.3.4 and library defaults, for a brand-new card reviewed at time `t`:

| Rating | Next due | State |
|---|---|---|
| Again | `t` + 1 min | Learning |
| Hard | `t` + 5.5 min | Learning |
| Good | `t` + 10 min | Learning |
| Easy | about `t` + 6 days | Review |

A second *Good* at the due time moves the card to Review with about 2 days. Tests assert the wrapper equals a **direct call to the library** for each rating (that proves the wrapper adds nothing wrong) and pin the minute-scale values above exactly and the day-scale ones within ±1 day, as a tripwire for library upgrades.

### 3.4 `queue.py`
```python
@dataclass(frozen=True) class DueWord:   word_id: UUID; due: datetime
@dataclass(frozen=True) class SlowWord:  word_id: UUID; severity: float       # higher = worse
@dataclass(frozen=True) class FreshWord: word_id: UUID; frequency_rank: int   # lower = more common

@dataclass(frozen=True)
class SessionPlan:
    due: list[UUID]; slow: list[UUID]; fresh: list[UUID]
    @property
    def ordered(self) -> list[UUID]: ...        # due + slow + fresh

def assemble_queue(due, slow, fresh, *, size=20, fresh_cap=8, mix=(0.4, 0.3, 0.3)) -> SessionPlan: ...
```
**Quotas:** `size × mix` rounded by **largest remainder, ties going to due reviews** (20 → 8 / 6 / 6).

**Algorithm** (the approved default in precise form — the freed-slot handling in step 1 and the top-up in step 4 are a formalisation to confirm, [proposal §4.1](../Proposal/track-a-v1-approach/track_a_v1_approach.md)):
1. `slow_taken = min(len(slow), quota_slow)`; `freed = quota_slow − slow_taken`.
2. `due_taken = min(len(due), quota_due + freed)`.
3. `fresh_taken = min(len(fresh), fresh_cap, size − due_taken − slow_taken)`.
4. If slots remain because no fresh words are available, top up with more due words.

**Order inside the plan:** due most overdue first (earliest `due`); slow worst first (highest `severity`); fresh lowest `frequency_rank` first; ties broken by `word_id` so the result is deterministic. `ordered` is due, then slow, then fresh ("reviews first, then the learn batch").

Worked examples (V1 reality: `slow` is empty):

| due available | slow | fresh available | result |
|:-:|:-:|:-:|:--|
| 20 | 0 | 20 | 14 due + 6 fresh = 20 |
| 14 | 0 | 20 | 14 due + 6 fresh = 20 |
| 10 | 0 | 20 | 10 due + 8 fresh = 18 |
| 5 | 0 | 20 | 5 due + 8 fresh = 13 |
| 0 | 0 | 30 | 8 fresh |
| 0 | 0 | 3 | 3 fresh |
| 30 | 0 | 0 | 20 due (top-up) |
| 0 | 0 | 0 | empty plan |

Sanity cases for later, when the slow slice is no longer empty: due 20, slow 6, fresh 20 → 8 / 6 / 6; due 20, slow 2, fresh 20 → 12 / 2 / 6 (4 freed slots go to due).

### 3.5 Tests (approved)
Table-driven `pytest` in the two new files. They need **no database**: the existing `conftest.py` only triggers its async database fixtures for tests that request `db_session`, so pure tests run without one. Cover: every row above; ordering and the tie-break; quota rounding; that `ordered` has no duplicates; the review table and the wrapper-equals-library check; every grading row. Existing tests are not modified (Axiom 5).

**Done when:** the new tests pass, the existing suite still passes, `pyproject.toml` shows the pin, and the TA-1 question is answered.

## 4. TA-2 — Per-learner State (the database)

> **Blocked until Reflex Arena Stage 3 has landed.** Needed from it: (1) the Alembic revision that creates `vocabulary`; (2) the public word-ID function in `Content` (`make_word_id(language_code, target_word, reading, sense_tag) -> UUID`). Also needed before the stage starts: the Track A lead's sign-off on the `vocabulary` schema. TA-2 is not blocked by Identity: the `user` table already exists.

**What it builds.** TA-1 is a calculator; TA-2 gives it a memory. It adds three tables and the functions around them, so that "I reviewed *casa* and got it right" is still true tomorrow, and after the vocabulary is re-seeded.
- **`user_word_progress`** — one row per learner and word: the FSRS state and when it is next due.
- **`review_logs`** — an append-only history of every review (it cannot be recreated later).
- **`user_language_state`** — per learner and language: the starting frequency rank (set by placement in TA-5) and the chosen Focus Track.

**What you can see afterwards:** tests, and rows in the database. Still no endpoints or screens.

**What it deliberately does not do:** compute ratings, build sessions (TA-1 did), seed any data, build `profiles`, or store `avg_reflex_ms` / `last_seen_image_ids` (nothing writes them in V1).

### 4.1 Files
```text
Source-code/Backend/app/modules/immersion/progress/
  __init__.py
  models.py          UserWordProgress, ReviewLogEntry, UserLanguageState (SQLAlchemy 2.0, Base from app.core.db)
  queries.py         the public functions below
Source-code/Backend/alembic/versions/<new revision>_immersion_progress.py     (its down_revision is Stage 3's vocabulary revision)
Source-code/Tests/Backend/test_immersion_progress.py
```
One linear migration history: never create a second Alembic head. Import the new models somewhere `alembic/env.py` already imports models, as Identity's models are.

### 4.2 Tables
**`user_word_progress`**

| Column | Type | Notes |
|---|---|---|
| `id` | UUID primary key | |
| `user_id` | UUID, not null | FK → `user.id`, **no cascade** |
| `word_id` | UUID, not null | FK → `vocabulary.id`, **no cascade** |
| `state` | smallint, not null | the library's state value |
| `step` | smallint, null | |
| `stability` | double precision, null | |
| `difficulty` | double precision, null | |
| `due` | timestamptz, not null | |
| `last_review` | timestamptz, null | |
| `created_at`, `updated_at` | timestamptz, not null | |

Unique `(user_id, word_id)`; index `(user_id, due)`.

**`review_logs`:** `id` (bigserial), `user_id`, `word_id`, `rating` (smallint, 1–4), `reviewed_at` (timestamptz); the same two foreign keys; index `(user_id, reviewed_at)`. Append-only: nothing updates or deletes a row.

**`user_language_state`:** primary key `(user_id, language_code)`; `placement_rank` integer, not null, default `1` (the start); `focus_track` text, null (one of `core_survival`, `fluency_news`, `culture_media`, `mastery_native`, set in TA-5); `created_at`, `updated_at`.

### 4.3 Public functions (the `Immersion` interface)
```python
async def get_due_words(session, user_id, language_code, now, limit) -> list[DueWord]
async def get_fresh_words(session, user_id, language_code, limit) -> list[FreshWord]
async def save_review(session, user_id, word_id, card: CardState, rating: Rating, reviewed_at) -> None
async def get_language_state(session, user_id, language_code) -> LanguageState
async def set_language_state(session, user_id, language_code, *, placement_rank=None, focus_track=None) -> LanguageState
```
- **`get_due_words`:** rows with `due <= now`, earliest first, up to `limit`.
- **`get_fresh_words`:** words in that language with **no** progress row for the user and `frequency_rank >= placement_rank`, lowest rank first, up to `limit`.
- **`save_review`:** upserts the progress row from `card` and appends a `review_logs` row, **in one transaction**.
- **`get_language_state`:** returns the row, creating the default (`placement_rank = 1`, `focus_track = None`) on first read.
- Other modules call these functions and never touch the tables directly.

### 4.4 Tests (approved)
Real Postgres through the existing `db_session` fixture, with a small loader that inserts about 50 `vocabulary` rows using Content's `make_word_id` (the full seed is not needed). Cover: **re-run the loader and confirm every progress row still joins to `vocabulary` and IDs are unchanged** (the TA-2 question); foreign keys reject unknown users and words; the unique constraint; `get_due_words` order and limit; `get_fresh_words` excludes seen words and honours `placement_rank`; `save_review` upserts and logs atomically; the language-state default; the migration upgrades and downgrades cleanly.

**Done when:** the new tests pass against real Postgres, the existing suite still passes, and the TA-2 question is answered. As with the Arena stages, Neon is not exercised by local Postgres; pool settings belong to whoever deploys first (see [`../Proposal/reflex_arena.md`](../Proposal/reflex_arena.md) §8.5).

## 5. Build Ladder

Exactly one stage is `current`.

| Stage | Scope | Status |
| --- | --- | --- |
| TA-1 | Scheduling core: review function, session builder, answer rules (§3) | **current** |
| TA-2 | Per-learner state: progress, review log, language state (§4) | **blocked** — waits for Reflex Arena Stage 3 (`vocabulary` table + word-ID function) |
| TA-3 | Core loop: learn batches and review sessions, API + UI (A2 + A3) | queued |
| TA-4 | Sentence exercises: Jumbler and Cloze (A4, A5) | queued |
| TA-5 | Placement and Pronunciation (A1, A6) | queued |
| TA-6 | GenAI jobs, Lyric/Text Lab, Daily Culture Drill, grammar card (A7, A8) | queued |
| TA-7 | First cross-track flow: `add_to_study_deck` | queued |
| TA-8 | Closed pool and telemetry | queued — not staged |

**Open items that must be decided before a queued stage becomes `next`** (the full register is in [proposal §9](../Proposal/track-a-v1-approach/track_a_v1_approach.md)):

| Stage | Open |
|---|---|
| TA-3 | how an exercise answer becomes a rating; the shared `current_user` export (Track B #43); **an example sentence per word needs a word-to-sentence link (G2), or placeholder sentences at first** |
| TA-4 | G2, and which stage seeds `sentences` |
| TA-5 | O4: does Pronunciation update FSRS |
| TA-6 | job redelivery semantics; review of GenAI output before it goes live |
| TA-7 | O1: who writes `user_word_progress` |
| TA-8 | O2: what "studied" means; O5: how reflex telemetry becomes a rating |

No time estimates are given for any stage, by design; replace that with actuals once TA-1 ships.

## 6. Dependencies

- **Reflex Arena:** Stage 3 gates TA-2 (above). Arena Stages 1–2 are client-only and independent of this ladder. The Arena's JSONB per-word log and its decisions on word IDs and the open pool are already settled and are not re-opened here.
- **Identity & Auth:** shipped (email/password with verification over SMTP; `GET /users/me`; `current_verified_user`). TA-1 and TA-2 need only the `user` table. A named shared user-dependency export is needed before TA-3.
- **Shared code:** the answer-checking rule lives in `app/core/` (non-domain code, per [`architecture.md`](../Foundational/architecture.md)); the Reflex Arena's server (its Stage 4) imports it from there rather than writing a third copy.

## 7. Baseline (Axiom 6)

Verified on `main` at `fb70a9d`: backend 89 passed against a real local Postgres 16 (not Neon); frontend 126 passed across 18 files; the Playwright cross-site E2E was not run. Re-run before starting each stage and record the result here.
