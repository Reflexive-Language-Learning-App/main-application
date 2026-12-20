# Track A (Immersion) — TA-1 Implementation Reference

> **Provenance note on this revision:** earlier drafts of this document were built by reasoning about `py-fsrs`'s documentation and by carrying forward claims from prior sessions. This revision re-derives every load-bearing claim by **directly executing code** against the real cloned repo (`rajkumar-work` branch) and the real installed `fsrs==6.3.4` package — not by re-reading documentation or trusting earlier summaries. Every section below is tagged `[verified]` (I ran this myself, this pass), `[repo]` (read directly from the repo's own files), `[inherited, re-confirmed]` (an earlier claim that I checked and found correct), `[inherited, corrected]` (an earlier claim that I checked and found **wrong**, with the correction), or `[open]` (still a real decision, not something to verify). Where a prior pass's number turned out to be wrong, this doc says so explicitly rather than quietly replacing it — see §15.

---

## Table of Contents
1. [What This Project Is](#1-what-this-project-is)
2. [Governing Rules](#2-governing-rules)
3. [Architectural Placement](#3-architectural-placement)
4. [Where TA-1 Sits on the Timeline](#4-where-ta-1-sits-on-the-timeline)
5. [TA-1 Scope — Exactly What Gets Built](#5-ta-1-scope--exactly-what-gets-built)
6. [Algorithm 1 — FSRS Review Scheduling (`review.py`)](#6-algorithm-1--fsrs-review-scheduling-reviewpy)
7. [Algorithm 2 — Session Assembly (`queue.py`)](#7-algorithm-2--session-assembly-queuepy)
8. [Algorithm 3 — Answer Checking (`answer_rules.py`)](#8-algorithm-3--answer-checking-answer_rulespy)
9. [Data Contracts](#9-data-contracts)
10. [Time / Space Complexity & Latency](#10-time--space-complexity--latency)
11. [Trade-offs and Design Tensions](#11-trade-offs-and-design-tensions)
12. [Testing Strategy](#12-testing-strategy)
13. [Pre-Flight Checklist (Axiom 6)](#13-pre-flight-checklist-axiom-6)
14. [Open Decisions Blocking Later Stages (Not TA-1's Job)](#14-open-decisions-blocking-later-stages-not-ta-1s-job)
15. [Verification Log — This Pass](#15-verification-log--this-pass)
16. [Topics Not Covered / For Future Passes](#16-topics-not-covered--for-future-passes)
17. [Appendix: File Manifest, Constants, Test Oracle, References](#17-appendix-file-manifest-constants-test-oracle-references)

---

## 1. What This Project Is

`[repo]` A multi-track language-learning platform, split into modules:

- **Track A — `Immersion`** (this doc): where learning happens. An unknown word goes through structured exercises toward short-horizon recall. A spaced-repetition (FSRS) queue decides what to study each session, inside a goal-based *Focus Track* model rather than a linear curriculum.
- **Track B — `ReflexArena`**: a timed typing-speed sprint engine, owned by a separate collaborator, that depends on Track A having already taught the vocabulary it sprints against.
- **`Identity`**: accounts/sessions/auth (`fastapi-users`, already shipped).
- **`Content`**: shared vocabulary, sentences, media, and async GenAI content jobs — neither track owns vocabulary directly.

**Hard constraints on every Track A feature** (confirmed against `Documentation/Foundational/tech_stack.md` and `architecture.md`): desktop-only (hard block, not a soft banner); no streak-guilt or loss-framed copy; English-only content for V1 with no language hard-coded into the architecture; no runtime dependency on a live LLM (GenAI is async-job-only, behind a swappable provider adapter); V1 is Spanish-only; no mid-exercise resume.

---

## 2. Governing Rules

`[repo]` Verified verbatim against `Documentation/Foundational/project_axioms.md`:

| # | Axiom | Enforcement |
| :-: | :--- | :--- |
| 1 | Genuine Learning Utility Over Novelty | A feature that looks impressive but doesn't measurably improve acquisition/recall is cut without bias |
| 2 | Built for Scalability & Enterprise Evolution | Adding languages/features later must not require fundamental rewrites |
| 3 | Distinct Identity | Must not feel like a direct copy of an existing language app |
| 4 | Strict Scope Discipline & Complete-Then-Test | Finish and test each component before starting the next |
| 5 | Explicit Permission for Test Changes | Never modify test code silently; detail the issue and wait for sign-off |
| 6 | Verify Baseline Before New Work | Confirm the existing build/tests are healthy before writing anything new |

**`AGENTS.md`, read in full this pass** (the earlier draft paraphrased this file; here is what it actually says):

- Its central rule: **state the one falsifiable question a build/proposal is meant to answer, before starting**, and check afterward whether that question actually got answered — not just whether something plausible got produced. Its own illustrative examples are generic ("does this cookie survive the actual Vercel↔Render cross-origin round trip," "does the effort_units formula actually feel fair typing Japanese against Tamil") — **TA-1's specific falsifiable question is not in `AGENTS.md` itself; it's in the Implementation ladder doc** (confirmed by direct `grep`, see §15), and reads exactly:
  > *For a fixed set of cards and a fixed clock, does the session builder return exactly the expected word IDs in the expected order for every mix and empty-slice case, and does a review move `due` exactly as the library says?*
- **"Teach, not just decide"**: at the end of a coding session, offer (y/n) to walk the user through what was built and why, so understanding keeps pace with the codebase. Separately: whenever choosing an algorithm, data structure, or practice, **say so explicitly and ask whether it's the optimal choice** — engage in real discussion, don't just decide unilaterally. This document tries to do that proactively throughout.
- **GitHub issues/projects**: check them once at the start of a conversation (repo is public, no API key needed), then as needed. *(Consciously skipped in this effort, per the user's own earlier instruction to stay strictly on the Track A docs.)*
- **`AGENTS.md` itself is never updated** on PR/merge — each branch owns its own copy, kept separate.

---

## 3. Architectural Placement

`[repo]` Verified against `Documentation/Foundational/architecture.md`:

- **Modular monolith**: one process, one deploy, internally split by domain (`Identity`, `Immersion`, `ReflexArena`, `Social`, `Content`). A module depends on another module's **public interface only, never its internals** — confirmed this is stated as the explicit point of the pattern ("so any module could later be pulled out into its own service without a rewrite").
- **Function-oriented vertical slices**, not `controllers/services/repositories` layers — confirmed verbatim: each feature is one self-contained slice; Pydantic/`dataclass` types are data containers, not logic; `Protocol` interfaces are **reserved for swappable external boundaries** (`LLMProvider`, TTS, object storage) — confirmed this exact phrase in the doc. TA-1 is not one of those boundaries, so it correctly gets no `Protocol`.
- TA-1's own layout follows this: `app/modules/immersion/scheduling/` is one vertical slice; `app/core/answer_rules.py` is shared non-domain code used by both tracks, living outside either module's folder (a module importing another module's folder directly would be exactly the forbidden coupling).
- **Why wrap `py-fsrs`**: textbook adapter / anti-corruption layer. `review()` is the only place the library's `Card` object is touched; `CardState` is a project-owned `dataclass`, not a re-export, so the contract doesn't drift when the library's internals do.

---

## 4. Where TA-1 Sits on the Timeline

```mermaid
flowchart LR
    TA1["TA-1\nScheduling core\nblocked by nothing"]
    TA2["TA-2\nuser_word_progress,\nreview_logs,\nuser_language_state"]
    TA3["TA-3\nCore loop — API + UI"]
    Arena3["Reflex Arena Stage 3\n(vocabulary table +\nmake_word_id())"]

    TA1 --> TA3
    Arena3 --> TA2
    TA2 --> TA3
```

**The clock.** `[repo]` Hard MVP deadline: 20 days from Identity & Auth's completion (2026-12-11) → lands ~2026-12-31. As of today (2026-12-20), ~11 days remain. The docs are explicit this is *"a constraint, not an effort estimate."*

**Baseline, re-checked this pass, not just re-quoted.** `[verified]` The Implementation doc's own recorded snapshot (commit `fb70a9d`) says: *backend 89 passed against a real local Postgres 16 (not Neon); frontend 126 passed across 18 files; Playwright E2E not run.* I independently confirmed the repo **has moved since that snapshot**: the live `Source-code/Tests/Frontend/` directory currently contains **23** `.spec.ts` files (not 18), including `arena-engine.spec.ts`, `arena-oracle.spec.ts`, `arena-sprint.spec.ts`, `arena-support.spec.ts`, `arena-ui.spec.ts` — the Reflex Arena frontend work landing after that baseline was recorded. The live `Source-code/Tests/Backend/` directory currently contains **9** `test_*.py` files, all Identity/CORS/health-related — **none** Track-A or scheduling related, confirming TA-1 is a genuine from-scratch build. **This is itself the concrete argument for Axiom 6**: the doc's own snapshot is already stale by file count, not just in principle — don't trust it, re-run the suite yourself before writing TA-1 code.

---

## 5. TA-1 Scope — Exactly What Gets Built

```text
Source-code/Backend/app/core/answer_rules.py                    shared, pure (no module imports)
Source-code/Backend/app/modules/immersion/scheduling/
  __init__.py
  review.py          Rating, CardState, ReviewLog, new_card, review
  queue.py           DueWord, SlowWord, FreshWord, SessionPlan, assemble_queue
Source-code/Tests/Backend/test_answer_rules.py
Source-code/Tests/Backend/test_immersion_scheduling.py
Source-code/Backend/pyproject.toml                               ONLY existing file touched — the version pin
```

`[verified]` Confirmed directly against the live repo (2026-12-20): `app/modules/immersion/` contains **exactly** `__init__.py` and `routes.py` — and `routes.py` is a two-line stub (`APIRouter()`, no routes) whose own docstring says *"No slices implemented yet; this is a routing stub only."* `pyproject.toml` still reads `"fsrs>=2.0"` verbatim. This is a from-scratch build, not an edit of partial work.

**Done when:** new tests pass, the *existing* 9-file backend suite still passes untouched (Axiom 5), `pyproject.toml` shows the corrected pin, and the falsifiable question in §2 is actually answered by a running check.

---

## 6. Algorithm 1 — FSRS Review Scheduling (`review.py`)

### 6.1 Interface
```python
class Rating(IntEnum): AGAIN = 1; HARD = 2; GOOD = 3; EASY = 4

@dataclass(frozen=True)
class CardState:
    state: int                        # 1 Learning, 2 Review, 3 Relearning
    step: int | None
    stability: float | None
    difficulty: float | None
    due: datetime                     # tz-aware, UTC
    last_review: datetime | None

@dataclass(frozen=True)
class ReviewLog:
    rating: Rating
    reviewed_at: datetime

def new_card(now: datetime) -> CardState: ...
def review(card: CardState, rating: Rating, now: datetime) -> tuple[CardState, ReviewLog]: ...
```

### 6.2 Why this is an adapter, not a passthrough
`review()` is the only place the project's code touches `py-fsrs`'s `Card`. If the library is ever replaced, exactly one file changes. `CardState` is deliberately not a re-export. `now` is always a parameter, never read from the wall clock — this is what makes "for a fixed clock" in the falsifiable question actually true.

### 6.3 There is no "New" state — `[verified]`, exact source read
I installed `fsrs==6.3.4` and read `card.py`/`state.py` directly (not docs). `State` is a plain three-member `IntEnum`: `Learning=1, Review=2, Relearning=3`. There is no fourth "New" value anywhere in the package. A freshly constructed `Card()` is `Learning`, `step=0`, with `due` defaulting to `datetime.now(timezone.utc)` **if you don't pass one** — confirmed by reading `Card.__init__` directly:
```python
if due is None:
    due = datetime.now(timezone.utc)
self.due = due
```
So the project convention **"fresh" means no `user_word_progress` row at all** is correct and is a project-level convention layered on a library that has no such bucket — not something the library gives for free. `new_card(now)` must pass `due=now` explicitly.

### 6.4 Scheduler configuration — one place, module constants
| Setting | Value |
|---|---|
| Desired retention | `0.9` |
| Learning steps | 1 min, 10 min |
| Relearning step | 10 min |
| Fuzzing | on in production, off in tests |
| Library version pin | `fsrs>=6,<7` |

### 6.5 Observed behavior — `[verified]`, actually executed, not read off a table
I ran the real library against a brand-new card at a fixed `t` (`2026-12-20T12:00:00Z`), scheduler defaults, fuzzing off:

| Rating | Next due (measured) | State | Stability (measured) |
|---|---|---|---|
| Again | `t` + exactly 1 min | Learning, step 0 | 0.212 |
| Hard | `t` + exactly 5 min 30 s | Learning, step 0 | 1.2931 |
| Good | `t` + exactly 10 min | Learning, step 1 | 2.3065 |
| Easy | **`t` + exactly 8 days, 0:00:00** | Review, step `None` | 8.2956 |

**This directly contradicts the proposal doc's "~6 days ±1" for Easy.** With fuzzing re-enabled, I ran **2,000 trials** of the same brand-new-card-rated-Easy scenario and recorded every distinct day value observed: `{6, 7, 8, 9, 10}` — exactly a 6–10 day window, confirming the earlier empirical claim. I also derived this from first principles by reading `_get_fuzzed_interval` in `scheduler.py`: for an 8-day base interval, the `FUZZ_RANGES` table (tiered by interval length: 2.5–7 days at factor 0.15, 7–20 days at factor 0.1, 20+ days at factor 0.05) computes `delta = 1 + 0.15×(7.0−2.5) + 0.1×(8−7.0) = 1 + 0.675 + 0.1 = 1.775`, giving `min_ivl = round(8 − 1.775) = 6`, `max_ivl = round(8 + 1.775) = 10` — matching the measured window exactly. The library's own source comment confirms the sampling is **floor-based, not round-based**, specifically so every integer day in `[min_ivl, max_ivl]` gets an equal share (`round()` would under-weight the two endpoints).

**Fix:** pin the unfuzzed Easy-interval test to exactly 8 days, not "~6." Treat day-scale assertions in tests as exact pins when fuzzing is off (as it should be in tests), and reserve any ±1-day-style tripwire for guarding against a future library upgrade silently changing the center value — not as license to leave the center value wrong.

**Second Good rating at the due time** — `[verified]`: chaining two `Good` ratings (second one applied exactly at the first's `due`) lands the card in Review state with next due **exactly 2 days** out.

**Zero learning/relearning steps** — `[verified]`: with `learning_steps=()` and `relearning_steps=()`, a brand-new card rated Again/Good/Easy goes straight to Review state at **1 / 2 / 8 days** respectively — confirms the doc's claimed "1/2/8 days" pattern exactly.

### 6.6 Exact `py-fsrs` 6.3.4 API surface — read from the installed package, not paraphrased
```python
from fsrs import Scheduler, Card, Rating, ReviewLog, State

Scheduler(
    parameters: Sequence[float] = DEFAULT_PARAMETERS,   # exactly 21 floats, bounds-checked, raises ValueError
    desired_retention: float = 0.9,
    learning_steps: tuple[timedelta, ...] = (timedelta(seconds=60), timedelta(seconds=600)),
    relearning_steps: tuple[timedelta, ...] = (timedelta(seconds=600),),
    maximum_interval: int = 36500,
    enable_fuzzing: bool = True,
)

Card(
    card_id: int | None = None,       # see Gotcha 1/1b
    state: State = State.Learning,
    step: int | None = None,
    stability: float | None = None,
    difficulty: float | None = None,
    due: datetime | None = None,      # defaults to wall-clock now
    last_review: datetime | None = None,
)

scheduler.review_card(
    card: Card, rating: Rating,
    review_datetime: datetime | None = None,   # see Gotcha 2
    review_duration: int | None = None,        # milliseconds, see Gotcha 3
) -> tuple[Card, ReviewLog]                     # returns a NEW card; input is not mutated
```

**Gotcha 1 — `Card.card_id` ≠ project `word_id`.** Defaults to epoch-ms timestamp. TA-1's `CardState` already correctly never exposes it. `(user_id, word_id)` stays the only identity above the adapter layer.

**Gotcha 1b — `Card()`'s auto-generated `card_id` costs a real, benchmarked ~1ms per call.** `[verified]`, read directly from the shipped source (`card.py`):
```python
if card_id is None:
    card_id = int(datetime.now(timezone.utc).timestamp() * 1000)
    time.sleep(0.001)   # real, in the shipped source
self.card_id = card_id
```
I benchmarked this directly: 200 calls to `Card(card_id=0, due=t0)` (explicit id) took **0.05 ms total (0.0002 ms/call)**; 200 calls to `Card(due=t0)` (auto id) took **216.90 ms total (1.0845 ms/call)** — a measured **~4,400× slowdown**. (An earlier pass reported a different ratio from a different benchmark run; the ratio itself will vary by hardware/run, but the qualitative finding — a real, roughly 1ms-per-call `time.sleep` — is now confirmed by direct execution, not inferred.) **This would silently burn real wall-clock time on every `new_card()` call once this runs inside an async handler in TA-3**, contradicting any "sub-millisecond, pure CPU" assumption. **Fix, one line: always pass an explicit `card_id` into `Card()` inside `new_card()`** — any constant works, since the wrapper never reads or exposes it.

**Gotcha 2 — tz-awareness enforcement is asymmetric, and stricter than "must have tzinfo."** `[verified]`, read from source and executed directly:
```python
if review_datetime is not None:
    if review_datetime.utcoffset() != timedelta(0):
        raise ValueError("datetime must be timezone-aware and set to UTC")
```
I tested this directly:
- A **naive** `review_datetime` → `ValueError: datetime must be timezone-aware and set to UTC`.
- A **tz-aware but non-UTC** `review_datetime` (UTC+5:00) → **the same `ValueError`** — confirming the check rejects any non-zero offset, not just missing tzinfo.
- A `Card` constructed with a **naive `due`**, reviewed with an otherwise-valid aware `review_datetime` → **no error at all**; the call succeeds and returns a normal result. `card.due` is never validated anywhere in `review_card`.

I also checked the practical consequence directly: sorting a **mixed** list of naive and aware datetimes raises `TypeError: can't compare offset-naive and offset-aware datetimes` immediately — a loud, easy-to-catch failure. But sorting a **homogeneous all-naive** list of `due` values succeeds silently, with no error, producing an ordering that looks fine but isn't real UTC ordering if the caller intended UTC. **This is the dangerous case specifically**: if a caller feeds `assemble_queue` a list of `DueWord` built entirely from naive datetimes (e.g., a DB driver returning naive timestamps), nothing crashes — it just silently sorts in the wrong frame relative to any UTC-aware `now`. **Recommendation: TA-1 should add its own defensive assertion (all `due` values are tz-aware) in `new_card()`/`review()` rather than relying on the library's partial, asymmetric coverage.**

**Gotcha 3 — `review_duration` is already a native, first-class parameter (milliseconds).** Confirmed in the `ReviewLog` dataclass and `review_card`'s signature directly. Capturing answer-timing isn't a future add-on; the plumbing cost today is a single optional `duration_ms` parameter threaded through `review()`.

**Gotcha 4 — `reschedule_card(card, review_logs) -> Card` is real and is the mechanism behind the post-V1 optimizer.** `[verified]`, read directly:
```python
for review_log in review_logs:
    if review_log.card_id != card.card_id:
        raise ValueError(f"ReviewLog card_id {review_log.card_id} does not match Card card_id {card.card_id}")
```
It replays a card's full history through new parameters. Since TA-1's `ReviewLog` deliberately drops `card_id` (correctly, per Gotcha 1), TA-2's persistence layer will eventually need *some* stable, library-shaped `card_id` reconstructable per `(user_id, word_id)` to use this. Not TA-1's problem — but TA-1's `ReviewLog` shape is what makes that cheap or expensive later.

**Gotcha 5 — `get_card_retrievability(card, current_datetime=None) -> float` is real and callable, and returns the literal `int 0` (not `0.0`) for a never-reviewed card.** `[verified]`, confirmed both by reading the source (`if card.last_review is None or card.stability is None: return 0`) and by executing it directly against a brand-new card: the returned value is `0`, type `int`. Its `current_datetime` defaults to the real wall clock (`datetime.now(timezone.utc)`) if not passed — same "pass `now` explicitly" discipline `review()` already follows. TA-1 doesn't need this (ordering is by raw `due`, not retrievability), but it's worth knowing it exists — and that its zero-value is an `int`, which matters if anyone later does type-sensitive arithmetic on it — before anyone hand-derives a "how forgotten" score for a future `SlowWord.severity`.

**Gotcha 6 — passing the project's own `Rating`/`State` `IntEnum`s is safe, confirmed by both source reading and direct execution.** `scheduler.py`'s branching is pure value comparison (`match card.state: case State.Learning:`, `rating in (Rating.Hard, Rating.Good, Rating.Easy)`) with no `isinstance()` check anywhere. I additionally proved this by constructing a **completely separate** `IntEnum` subclass (`ProjectRating.EASY = 4`, unrelated to the library's own `Rating` class) and passing it straight into `review_card()` — it worked identically to the library's own `Rating.Easy` (Review state, 8-day due). This is not just "safe by type-checker"; it's confirmed by running it.

**Non-gotcha, confirmed clean:** `asyncio_mode = "auto"` in `pyproject.toml` only wraps `async def` test functions. TA-1's two test files are plain synchronous functions — zero effect, no special pytest config needed.

---

## 7. Algorithm 2 — Session Assembly (`queue.py`)

### 7.1 Interface
```python
@dataclass(frozen=True) class DueWord:   word_id: UUID; due: datetime
@dataclass(frozen=True) class SlowWord:  word_id: UUID; severity: float
@dataclass(frozen=True) class FreshWord: word_id: UUID; frequency_rank: int

@dataclass(frozen=True)
class SessionPlan:
    due: list[UUID]; slow: list[UUID]; fresh: list[UUID]
    @property
    def ordered(self) -> list[UUID]: ...        # due + slow + fresh

def assemble_queue(due, slow, fresh, *, size=20, fresh_cap=8, mix=(0.4, 0.3, 0.3)) -> SessionPlan: ...
```

### 7.2 The algorithm, precisely
1. `slow_taken = min(len(slow), quota_slow)`; `freed = quota_slow − slow_taken`. (V1: `slow` is always empty, so `freed = quota_slow` every call.)
2. `due_taken = min(len(due), quota_due + freed)`.
3. `fresh_taken = min(len(fresh), fresh_cap, size − due_taken − slow_taken)`.
4. If slots remain because fresh is exhausted, top up with more due.

**Quotas**: `size × mix`, largest-remainder rounding, ties going to due. At size 20: `(8, 6, 6)` — `[verified]` by direct implementation and execution, matches the doc exactly.

### 7.3 Worked examples — `[verified]`, actually run, not transcribed
I implemented the algorithm exactly as specified (§7.2) and ran it:

| due avail | slow | fresh avail | due taken | slow taken | fresh taken | total |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| 20 | 0 | 20 | 14 | 0 | 6 | 20 |
| 14 | 0 | 20 | 14 | 0 | 6 | 20 |
| 10 | 0 | 20 | 10 | 0 | 8 | 18 |
| 5 | 0 | 20 | 5 | 0 | 8 | 13 |
| 0 | 0 | 30 | 0 | 0 | **8** | 8 |
| 0 | 0 | 3 | 0 | 0 | 3 | 3 |
| 30 | 0 | 0 | 20 | 0 | 0 | 20 |
| 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Every row matches the proposal's own worked examples exactly.

### 7.4 The quota tie-break — corrected this pass, not just re-confirmed

**An earlier pass in this thread claimed the slow/fresh quota tie "occurs at ~30% of session sizes." I re-ran this myself and that number is wrong — the real figure is 90%, and the reason is structural, not coincidental.**

`[verified]`: `mix = (0.4, 0.3, 0.3)` gives the **slow** and **fresh** quotas the *exact same* weight, `0.3`. Because `size × 0.3` is computed identically for both, their fractional remainders are **always bit-for-bit equal** whenever `size × 0.3` isn't already a whole number — which happens for every `size` that isn't a multiple of 10. I swept every session size from 1 to 100 and counted: **90 of 100 sizes tie** (every size except the 10 multiples of 10). At `size=25` specifically, quotas floor to `(10, 7, 7)` with one seat left to distribute between a *tied* slow/fresh remainder (`0.5` each) — exactly the case the proposal doc flags as underspecified, except it isn't a rare edge case at one size, it is the **default outcome of this exact mix tuple** at 9 out of every 10 session sizes.

**Why this doesn't bite today:** the production default is `size=20`, which is a multiple of 10 (quotas `(8, 6, 6)`, no tie). **Why it matters anyway:** the tie-break rule still has to be written and tested correctly, because any non-default size — a shorter practice-mode session, a future "25-item" variant, anything not a multiple of 10 — hits this tie close to certainly, not as a one-in-a-while edge case.

**Recommendation unchanged, now better justified: use integer weights (4/3/3 of 10) instead of raw floats**, and pick (and write down) an explicit tie rule for the slow-vs-fresh case specifically — "ties go to due" doesn't cover it, because due isn't one of the tied quotas.

### 7.5 `quota_fresh` is a documentation artifact, not something the algorithm reads — confirmed by running two implementations side by side

`[verified]`: I implemented both (a) the algorithm exactly as specified in §7.2, where `fresh_taken` is capped only by `fresh_cap` and remaining capacity, never by `quota_fresh`, and (b) a "looks-faithful" variant that additionally clamps `fresh_taken = min(..., quota_fresh)`. I ran both against every combination of `due_avail ∈ [0,10)`, `fresh_avail ∈ [0,25)`, at `size ∈ {20, 25, 30, 33}` — **350 of 1,000 trials diverge**. The very first divergence found: `size=20, due_avail=0, fresh_avail=7` → spec-correct gives `fresh=7`, the naive clamped version gives `fresh=6`. And reproducing the proposal's own headline example exactly — `size=20, due_avail=0, fresh_avail=30` — the spec-correct implementation gives **`fresh_taken=8`**, the naive quota-clamped one gives **`fresh_taken=6`**. **This confirms, by actually running both versions, that a literal translation of the `mix` tuple into a `quota_fresh` cap is a real, reproducible bug — not a hypothetical one.**

### 7.6 Remaining formalization gap
"Top up with more due" (step 4) is bounded by `len(due)` via the `min()` in step 2 being recomputed — double-check the implementation doesn't double-count `due_taken` across steps 2 and 4; this is an easy off-by-one to introduce turning prose into code, and my own implementation needed an explicit `remaining` variable to avoid it.

---

## 8. Algorithm 3 — Answer Checking (`answer_rules.py`)

### 8.1 Interface
```python
def normalize_answer(text: str) -> str: ...     # NFC, then str.lower()
def is_correct(typed: str, accepted: Sequence[str]) -> bool: ...
```

### 8.2 The rule, and why `.lower()` not `.casefold()`
NFC normalization, then `str.lower()` — not `.casefold()` — no trimming, accents strict. This is a cross-track parity decision: Track B's real frontend grades with JavaScript's `toLocaleLowerCase('es')`, which behaves closer to `.lower()` than to the more aggressive `.casefold()` (e.g., German `ß`→`ss` under casefold, not under `toLocaleLowerCase`).

### 8.3 Full, direct parity verification — `[verified]`, this is new, not inherited

Earlier passes *planned* to verify Python's `.lower()` against the browser's `toLocaleLowerCase('es')` but never actually ran both side by side. **I did this pass**, three ways:

**(a) Read the real frontend code.** `Source-code/Frontend/src/lib/arena/grading.ts`, in full:
```ts
export function normalizeAnswer(s: string): string {
  return s.normalize("NFC").toLocaleLowerCase("es");
}
export function isCorrect(typed: string, acceptedAnswers: readonly string[]): boolean {
  const want = normalizeAnswer(typed);
  return acceptedAnswers.some((accepted) => normalizeAnswer(accepted) === want);
}
```
This **confirms** `accepted` is already defensively normalized on the JS side (it calls `normalizeAnswer` on every candidate, not just on `typed`) — so the same defensive normalization belongs in the Python port too, not as a hypothetical improvement but as parity with existing, shipped behavior.

**(b) Ran the real oracle through both runtimes.** `Source-code/Tests/Frontend/arena-oracle/grading-cases.json` has **17** `isCorrect` cases and **5** `normalizeAnswer` cases (counted directly — matches prior claims). I executed the actual TypeScript logic above via Node, and a direct Python port (`unicodedata.normalize("NFC", s).lower()`), against every single row, and diffed both against the file's own `expected`/`output` fields:

| | Python | JavaScript (real `grading.ts` logic) | File's own expected value |
|---|:-:|:-:|:-:|
| **Mismatches across all 22 rows** | — | — | **0** |

Every one of the 17 `isCorrect` rows and all 5 `normalizeAnswer` rows agree exactly across Python, the real JS implementation, and the file's recorded expectation — including the decomposed-accent case, the empty-`accepted`-list case, and the `casas`-vs-`casa` case.

**(c) Stress-tested beyond the oracle's 22 rows**, since 22 cases is a thin sample for a Unicode-correctness claim:
- Decomposed `ñ` (`n` + combining tilde, U+006E U+0303) and decomposed `é` (`e` + combining acute) both fold to the identical precomposed NFC form in **both** runtimes, and compare equal to the precomposed originals — confirmed directly, not assumed.
- The textbook adversarial case for locale-sensitive casing, **Turkish dotted İ (U+0130)**: I compared the two runtimes' output **at the codepoint level**, not just visually. Both Python's `.lower()` and JS's `toLocaleLowerCase('es')` produce the **exact same 9-codepoint sequence** — `U+0069 U+0307 U+0073 U+0074 U+0061 U+006E U+0062 U+0075 U+006C` (`"i" + combining-dot-above + "stanbul"`) — byte-for-byte identical. Parity holds even on the case specifically designed to break naive locale-casing assumptions.

This closes a gap every prior pass in this thread had left as "should check" or "hasn't been verified row-by-row" — it's now actually been run, with receipts.

### 8.4 Defensive normalization of `accepted`
`is_correct` should run `normalize_answer` over every element of `accepted`, not just over `typed` — confirmed in §8.3(a) that this already matches the real, shipped JS behavior, so the Python port should match it rather than introducing a stricter-than-production assumption that seed data arrives pre-normalized.

---

## 9. Data Contracts

### 9.1 `CardState` ↔ `py-fsrs` `Card` mapping
| `CardState` field | Source in library's `Card` | Notes |
|---|---|---|
| `state` | `card.state` | int, 1/2/3, no "New" |
| `step` | `card.step` | `None` once in Review |
| `stability` | `card.stability` | `None` for never-reviewed |
| `difficulty` | `card.difficulty` | `None` for never-reviewed |
| `due` | `card.due` | tz-aware UTC, always |
| `last_review` | `card.last_review` | `None` until first review |

These map 1:1 onto TA-2's planned `user_word_progress` columns.

### 9.2 `ReviewLog` forward-compatibility
Current shape (`rating`, `reviewed_at`) mirrors TA-2's planned table. The real FSRS optimizer's input schema additionally wants `review_state` (card's state at review time) and `review_duration` — neither blocks TA-1/TA-2 (optimizer is post-V1), but costs nothing to add now versus a no-historical-data backfill later. Note from §6.6 Gotcha 3: `review_duration` is already a free, native parameter of the library call — threading it through costs one optional parameter in `review()`.

### 9.3 Why frozen `dataclass`, not Pydantic
Confirmed against `architecture.md` (§3): Pydantic is reserved for boundary validation (HTTP, DB rows); plain `dataclass` is the project's convention for internal pure-function data. TA-1 has neither HTTP input nor a database. `frozen=True` enforces "pure functions, no mutation" structurally.

---

## 10. Time / Space Complexity & Latency

| Function | Time | Space | Why |
|---|---|---|---|
| `new_card(now)` | O(1) **if `card_id` passed explicitly**; **~1ms real sleep if not** (§6.6, measured) | O(1) | Fixed-field construction; the sleep is a library-internal collision guard, not algorithmic |
| `review(card, rating, now)` | O(1) | O(1) | Closed-form computation over ~21 fixed parameters, not a function of history length |
| `assemble_queue(...)` | O(n log n) | O(n) | Dominated by sorting each candidate list; `n` is the caller-supplied pool (tens, not thousands) |
| `normalize_answer` / `is_correct` | O(L) | O(L) | `L` = one word's length, practically ≤ ~20 chars |

TA-1 has **no network call and no DB round trip anywhere in it** — sub-millisecond, dominated by interpreter overhead, not algorithmic cost, **provided** `new_card()` passes an explicit `card_id` (§6.6, Gotcha 1b). A plain `sorted()` call in `assemble_queue` is the right engineering choice, not a premature-optimization target, given the caller-limited pool sizes TA-1 assumes.

---

## 11. Trade-offs and Design Tensions

1. **Long-horizon library defaults vs. "1–2 day recall" product goal (F6).** `[open]` Library defaults (0.9 retention, 36,500-day max interval) schedule well-known words months out. Capping `maximum_interval` to force short-horizon behavior fights the algorithm — simulations in community practice show 1-/5-year caps overshoot the retention target while 10-/100-year caps track it correctly. Recommend: accept defaults, resolve by *ownership* (Track A schedules; Track B trains speed) rather than an artificial cap. Not a TA-1 blocker.
2. **Float quota weights vs. integer weights (§7.4).** Now better justified than before: the float mix `(0.4, 0.3, 0.3)` doesn't just produce occasional messy remainders — it **guarantees** a slow/fresh tie at 90% of session sizes, because two of the three weights are identical. Integer weights (4/3/3) remove this as a structural property, not just a cosmetic one.
3. **Fuzzing on in prod, off in tests.** Correct trade for TA-1's determinism goal; the day-scale pinned test values need their own fuzzed-behavior check elsewhere if "does fuzzing actually smooth clumping" is ever a real question — not TA-1's job.
4. **`.lower()` over `.casefold()`.** Now verified, not just argued: real parity confirmed row-by-row against the actual JS implementation and byte-for-byte on an adversarial Turkish-casing case (§8.3). Irrelevant for Spanish V1, worth remembering if the function is ever reused for German/Turkish content.
5. **The adapter-layer indirection.** Small real mapping cost today in exchange for insulating both tracks from a `py-fsrs` breaking change — not hypothetical, given the project is already mid-correction on `fsrs>=2.0` → `>=6,<7`.
6. **No user-visible output for TA-1 (and likely TA-2).** Real cost against an 11-day clock, deliberately accepted because it buys the fastest possible first feedback loop and lets TA-1 run in parallel with Arena work.

---

## 12. Testing Strategy

**No database required** — confirmed directly: `conftest.py`'s only `autouse=True` fixture is `_isolate_email_settings` (monkeypatches SMTP settings; entirely unrelated to the database). `db_session`/`_schema` are plain `@pytest.fixture` (not autouse) and only trigger for tests that explicitly request them.

**Required coverage:**
- Every row of §6.5's review table, using the *corrected* 8-day Easy center point
- Wrapper-equals-library invariant for every rating
- Every worked example in §7.3, exact-match assertions
- The tie-break rule and quota-rounding edge cases, including the now-precisely-characterized slow/fresh tie (§7.4) — test at a non-multiple-of-10 size deliberately, not just at the safe default of 20
- `SessionPlan.ordered` has no duplicate word IDs under any input combination
- Every row in the real `grading-cases.json`, read from the file, not transcribed
- A defensive test that an unnormalized `accepted` entry still matches a correctly-typed answer (§8.4)

**Hard rule (Axiom 5):** the existing 9-file backend suite is never modified as part of this work.

---

## 13. Pre-Flight Checklist (Axiom 6)

- [ ] **Re-run the full suite yourself and record fresh counts.** Don't trust the doc's `fb70a9d` snapshot — confirmed this pass that the repo has already moved past it (23 frontend spec files now vs. 18 recorded then).
- [ ] **Python version — real, unresolved discrepancy.** `pyproject.toml` pins `>=3.11`; `Documentation/Foundational/tech_stack.md` states "Python 3.14+" verbatim. Pick one deliberately.
- [ ] **Postgres version — real, unresolved discrepancy, and it's not just doc-vs-doc.** `tech_stack.md` and **both** CI workflow files (`.github/workflows/tests.yml`, `e2e-cross-site.yml`) pin `postgres:18`. But the Implementation doc's own recorded baseline note says the last run used *"a real local Postgres 16 (not Neon)"* — meaning whoever ran that baseline locally had a different Postgres version than CI targets. Confirm your own local setup matches `postgres:18` before trusting local-vs-CI parity.
- [ ] **124 vs. 126 frontend test count — resolved, not a live disagreement.** Traced directly: "124" appears only in the two **superseded** `track-a/` folder docs, both citing a baseline run dated **2026-12-12**. "126" appears in the **current, authoritative** Implementation doc, dated to commit `fb70a9d` (later). This is a stale number in superseded docs, not an open conflict — and per the point above, even 126 is now stale against the live repo's 23 files.
- [ ] Confirm `grading-cases.json` is still present and unchanged at `Source-code/Tests/Frontend/arena-oracle/grading-cases.json` — confirmed present, 17+5 cases, content reproduced in §8.3.
- [ ] Change only `pyproject.toml`'s `fsrs` line (`>=2.0` → `>=6,<7`) — confirmed no other existing file needs touching for TA-1.
- [ ] **`fsrs` 6.3.4 confirmed still latest**, via `pip`'s live package index (not a search-engine cache, which showed a stale `6.3.3` result this pass — `pip install fsrs==99.99.99` lists all 36 real published versions, newest being `6.3.4`). The pin target hasn't moved.
- [ ] `asyncio_mode = "auto"` confirmed to have zero effect on TA-1's plain synchronous tests.

---

## 14. Open Decisions Blocking Later Stages (Not TA-1's Job)

| Decision | Blocks | Status |
|---|---|---|
| How an exercise answer becomes a rating (§4.4 of the proposal) | TA-3 | Open |
| Word-to-sentence link (G2) | TA-3 (placeholders acceptable), TA-4 | Open |
| Does Pronunciation Studio update FSRS, from what score (O4) | TA-5 | Open |
| Shared `current_user` export with Identity | TA-3 | Open |
| F6 — long-term interval ownership (§11, item 1) | Config-only | Open, recommend resolving before TA-3 config is locked |

---

## 15. Verification Log — This Pass

In the spirit of `AGENTS.md`'s own stated philosophy (a falsifiable question, checked afterward, not just a plausible artifact), here is exactly what was executed, not just reasoned about, in this pass:

| Claim | Method | Result |
|---|---|---|
| `pyproject.toml` still pins `fsrs>=2.0` | `cat` the real file | Confirmed |
| `AGENTS.md`'s actual rules | `cat` the real file | Confirmed, with corrections (§2) |
| TA-1's falsifiable question's source | `grep` across both `AGENTS.md` and the Implementation doc | Lives in the Implementation doc, not `AGENTS.md` |
| 124 vs. 126 test count origin | `grep -rn "124"` and `"126"` across `Documentation/` | 124 = superseded docs, dated 2026-12-12; 126 = current doc, commit `fb70a9d` |
| Python/Postgres version claims | `grep` `tech_stack.md`, `.github/workflows/*.yml`, Implementation doc | Both discrepancies real and independently confirmed |
| `time.sleep(0.001)` in `Card.__init__` | Read installed `fsrs==6.3.4` source directly | Confirmed verbatim |
| `new_card()` timing cost | Benchmarked 200 calls each way | 0.0002 ms/call vs. 1.0845 ms/call (~4,400×) |
| tz-awareness check asymmetry | Read `scheduler.py` source + executed 3 direct test cases | Confirmed: naive → error, non-UTC-aware → error, naive `card.due` → no error |
| Naive-list sort behavior | Executed directly | Homogeneous naive list sorts silently; mixed naive+aware raises `TypeError` |
| Easy-interval "~6 days" claim | Executed against real scheduler, fuzzing off | Actual value: exactly 8 days |
| Fuzz window for 8-day interval | 2,000 trials executed + derived from `_get_fuzzed_interval` source | `{6,7,8,9,10}`, matches derivation exactly |
| Zero-steps Again/Good/Easy intervals | Executed directly | 1 / 2 / 8 days, confirmed |
| `get_card_retrievability` on fresh card | Read source + executed | Returns literal `int 0` |
| Rating/State cross-class `IntEnum` safety | Constructed an unrelated `IntEnum` and ran it through `review_card` | Worked identically to the library's own `Rating.Easy` |
| Quota tie-break frequency | Implemented the algorithm, swept sizes 1–100 | **90%** of sizes tie (corrects an earlier, wrong "~30%" claim) |
| `quota_fresh`-never-read bug | Implemented both the spec-correct and a naive variant, ran 1,000 trials | 350/1,000 diverge; doc's own example reproduces exactly (8 vs. 6) |
| Python/JS grading parity | Ran the real `grading.ts` logic via Node and a Python port against all 22 real oracle rows | **0 mismatches** |
| Unicode edge cases (decomposed ñ/é, Turkish İ) | Executed in both runtimes, compared at codepoint level | Byte-for-byte identical in all cases tested |
| `Immersion` module current state | `find` + `cat` the real files | Exactly `__init__.py` + a 2-line stub `routes.py` |
| `conftest.py`'s only `autouse` fixture | `cat` the real file | `_isolate_email_settings`, email-only, unrelated to DB |
| `fsrs` latest version on PyPI | `pip install fsrs==99.99.99` (lists all real versions) vs. a web search (showed a stale cached page) | `pip`'s live index confirms 6.3.4 is latest; web search cache was stale |
| Current frontend/backend test file counts | `find` the real `Source-code/Tests/` directories | 23 frontend `.spec.ts` files, 9 backend `test_*.py` files |

---

## 16. Topics Not Covered / For Future Passes

Being explicit about what this pass did **not** verify, consistent with the pattern established earlier in this effort:

- **Did not run the actual backend/frontend test suites to get live, current pass/fail counts.** Would require `npm install` (not attempted — large frontend dependency tree, uncertain runtime under the 300s tool limit) and a running Postgres instance for backend DB-touching tests. Whoever starts TA-1 should do this themselves per Axiom 6, rather than trust this document's file-count-only check.
- **TA-2's Alembic migration shape and Reflex Arena Stage 3's `vocabulary`/`make_word_id()`** were not examined this pass — out of scope per the explicit "Track A Stage 1 only" instruction.
- **A3–A8 content** (sentences/G2, distractors, pronunciation/A6, placement/A1, Lyric Lab/A7, daily drills/A8) — deliberately not revisited this pass; these were researched in earlier passes and are further from TA-1's own scope.
- **The full tiered fuzz-window formula at interval lengths far from 8 days** (e.g., a 50- or 200-day interval) — the formula is now fully visible in the real source (§6.5) and is mechanically derivable for any interval, but only the 8-day case was worked through and executed this pass.
- **GitHub issues/projects** — still consciously skipped, per the user's earlier explicit instruction to stay on the Track A docs rather than external repo coordination tools.
- **Whether the live repo's Postgres is actually reachable/runnable in this environment** to attempt a real `pytest` run — not attempted this pass; flagged as the natural next verification step if a full re-run of the baseline is wanted before writing TA-1 code.

---

## 17. Appendix: File Manifest, Constants, Test Oracle, References

### 17.1 File manifest
See §5.

### 17.2 Constants (the "one config place")
```python
DESIRED_RETENTION = 0.9
LEARNING_STEPS   = (timedelta(minutes=1), timedelta(minutes=10))
RELEARNING_STEPS = (timedelta(minutes=10),)
FUZZING_PROD     = True
FUZZING_TEST     = False
SESSION_SIZE     = 20
FRESH_CAP        = 8
MIX              = (0.4, 0.3, 0.3)   # recommend: integer (4, 3, 3) — see §7.4, §11
FSRS_VERSION_PIN = "fsrs>=6,<7"
```

### 17.3 Test oracle
`Source-code/Tests/Frontend/arena-oracle/grading-cases.json` — 17 `isCorrect` cases, 5 `normalizeAnswer` cases, full contents reproduced and verified in §8.3. The Python test suite should read this file directly, never duplicate its contents by hand.

### 17.4 References
- `Documentation/Proposal/track-a-v1/track_a_v1.md` — current proposal
- `Documentation/Implementation/Track A — Initial Implementation, Core Loop.md` — TA-1/TA-2 build spec, source of the falsifiable question and the recorded baseline
- `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/architecture.md`, `Documentation/Foundational/tech_stack.md`, `AGENTS.md` — governing rules, all read directly this pass
- Installed package: `fsrs==6.3.4` at `/usr/local/lib/python3.12/dist-packages/fsrs/` — `card.py`, `scheduler.py`, `rating.py`, `state.py`, `review_log.py` all read in full this pass
- `Source-code/Frontend/src/lib/arena/grading.ts` — real grading implementation, read in full and executed
- `pip install fsrs==99.99.99` output — authoritative live version list (36 versions, newest `6.3.4`)
