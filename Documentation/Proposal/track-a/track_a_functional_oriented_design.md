# Track A — Function-Oriented Analysis & Design (FOA/FOD)

> **Status:** Proposal (analysis pass — desk-checked against the specs, no code written for it)
> **Owner:** Track A lead
> **Grounded in:** [`track_a_initial_proposal.md`](track_a_initial_proposal.md) (Track A constraints), [`../reflex_arena.md`](../reflex_arena.md) (Track B mechanics, scoring, wire contract), [`../../Foundational/initial Idea.md`](../../Foundational/initial%20Idea.md) (origin feature set and 10-table schema — an early draft, so where the two proposals disagree with it, the proposals win), [`../../Foundational/architecture.md`](../../Foundational/architecture.md), [`../../Foundational/project_axioms.md`](../../Foundational/project_axioms.md)
> **Baseline:** backend 89 tests and frontend 124 tests pass. `Immersion`, `ReflexArena`, `Content` and `Social` exist only as empty routing stubs (`Source-code/Backend/app/modules/*/routes.py`), so nothing below describes built code.

## 0. Falsifiable question (per `AGENTS.md`)

`architecture.md` says a module may depend on another module's **public interface, never its internals**, and that features are function-oriented vertical slices. Track A and Track B are two of those modules, and both proposals say they trade data constantly. The question:

> **Once Track B's settled mechanics are modeled alongside Track A's, can every data flow that crosses the `Immersion` ↔ `ReflexArena` boundary be written as a call to a public function with plain-data parameters (data coupling), or does at least one flow have no home except a shared table?**

The check is in **§8**. The short answer: yes, all six boundary flows can be function calls, but the documents as written describe them as shared-table access, and **two of the six have no defined contract at all** (§7).

This is a desk check against specs, not a running system. §9 says what that does and does not prove.

---

## 1. Method

Structured analysis and design (Yourdon/DeMarco style): a context diagram (Level 0 DFD) fixes the boundary; a Level 1 DFD splits the system into processes; functional decomposition splits those into functions; a data dictionary names every data item and its owner; a structure chart gives the module hierarchy with its parameters ("couples"). The result is graded on **cohesion** (functional is the goal) and **coupling** (data coupling is the goal; common coupling through a shared store and content coupling into another module's internals are what to catch).

Track A is decomposed in full. Track B appears as an external entity with only the behaviour that touches Track A; its internal design is out of scope here by the ownership split in `track_a_initial_proposal.md` §2.

---

## 2. Context diagram (Level 0 DFD)

```mermaid
flowchart TB
    Learner((Learner))
    TrackA[["TRACK A<br/>Immersion module"]]
    TrackB["Track B<br/>ReflexArena module"]
    Identity["Identity module<br/>session, profile"]
    Content["Content module<br/>seeded vocab, sentences, media<br/>+ async GenAI jobs"]

    Learner -->|"session start, answers, speech, uploads"| TrackA
    TrackA -->|"batches, feedback, audio, images, queue"| Learner

    Identity -->|"user_id, active_target_locale, native_language"| TrackA
    Content -->|"vocabulary, sentences, word_images"| TrackA
    TrackA -->|"extraction request (event)"| Content
    Content -->|"extracted vocab, notes, cloze Qs (event)"| TrackA

    TrackA -->|"studied pool, custom-deck pool"| TrackB
    TrackB -->|"review telemetry, study-deck adds"| TrackA
```

External entities and why each is there:

- **Learner** — the only human actor.
- **Identity** — supplies the authenticated `user_id` and the profile fields Track A reads (`active_target_locale`, `native_language`). The origin draft's schema puts those on `profiles`; today the migrations create only the identity tables (`user`, `oauth_account`, `accesstoken`, `refresh_token`), so `profiles` is unbuilt.
- **Content** — owns the seeded `vocabulary`, `sentences`, `word_images` tables and, per `architecture.md`, the async GenAI jobs behind the swappable `LLM_PROVIDER`. GenAI is never on a synchronous Track A request path (origin guardrail "No Live LLM Dictionary Lookups"; `track_a_initial_proposal.md` Q58).
- **Track B** — the sibling module. The two arrows between it and Track A are the seam this document exists to pin down; §7 breaks them into six flows.

---

## 3. Level 1 DFD — Track A's eight processes

P1–P8 map one-to-one to A1–A8 in the origin draft.

```mermaid
flowchart TB
    Learner((Learner))
    B["Track B<br/>ReflexArena"]

    subgraph TrackA["Track A — Immersion"]
        P1["P1 Onboarding and<br/>Script Primer"]
        P2["P2 Smart Queue<br/>Session Builder"]
        P3["P3 Dual-Coded<br/>Learn Batches"]
        P4["P4 Sentence Jumbler"]
        P5["P5 Cloze Reader"]
        P6["P6 Pronunciation Studio"]
        P7["P7 Lyric and Text Lab"]
        P8["P8 Daily Culture Drill"]
        PX["PX Boundary interface<br/>(public functions)"]
    end

    D1[("vocabulary")]
    D2[("sentences")]
    D3[("user_word_progress")]
    D4[("user_custom_decks")]
    D5[("daily_culture_drills<br/>daily_topic_history")]
    D6[("word_images")]

    Learner <--> P1
    P1 -->|"placement rank"| D3
    D3 -->|"due reviews"| P2
    D1 -->|"frequency-ranked words"| P2
    PX -->|"slow-reflex words"| P2
    P2 -->|"queue: due / slow / fresh"| P3
    D6 --> P3
    Learner <--> P3
    P3 -->|"review outcome"| PX
    D2 --> P4
    Learner <--> P4
    P4 -->|"review outcome"| PX
    D2 --> P5
    Learner <--> P5
    P5 -->|"review outcome"| PX
    Learner <--> P6
    Learner -->|"mp3 / pasted text"| P7
    P7 --> D4
    D5 --> P8
    Learner <--> P8
    P8 -->|"review outcome"| PX
    PX <--> D3
    PX <-->|"the six boundary flows, section 7"| B
    D4 -->|"custom-deck pool"| PX
```

**PX is new relative to the origin draft.** It is not a feature; it is the one place that owns `user_word_progress` writes and answers Track B. Every other process reaches FSRS state only through it. The reason is §7–§8.

P6's output is drawn going nowhere because **no source says whether Pronunciation Studio updates FSRS**. The origin draft describes speaking practice and Levenshtein scoring only. Treating it as an FSRS writer would be an invented rule; it is left as open question O5 (§10).

---

## 4. Functional decomposition

P2 is decomposed first because it is the process with the most inputs. P1, P3, P4, P5 and P7 follow, since each exposed a gap against the schema.

```mermaid
flowchart TD
    P2["P2 Smart Queue Session Builder"]
    P2 --> P2a["get_due_reviews<br/>reads fsrs_state, due_at"]
    P2 --> P2b["get_slow_reflex_words<br/>via PX; may return empty"]
    P2 --> P2c["get_fresh_discovery_words<br/>reads frequency_rank, from placement rank"]
    P2 --> P2d["assemble_queue<br/>40/30/30 mix, with cold-start rule"]

    P3["P3 Dual-Coded Learn Batches"]
    P3 --> P3a["select_batch_words<br/>5 to 8 words"]
    P3 --> P3b["attach_media<br/>audio_url; image only if is_visualizable"]
    P3 --> P3c["grade_answer<br/>NFC, accepted_answers"]
    P3 --> P3d["record_review_outcome<br/>via PX"]

    P7["P7 Lyric and Text Lab"]
    P7 --> P7a["ingest_source<br/>paste, or mp3 upload"]
    P7 --> P7b["request_extraction<br/>publish event to Content"]
    P7 --> P7c["persist_custom_deck<br/>on result event"]
    P7 --> P7d["expose_deck_as_pool<br/>via PX"]
```

Notes that the diagram can't carry:

- **P2d cold start.** A new learner has no reflex data, so the 30% slow-reflex slice is empty. No document says where those slots go. A rule is needed (open question O3). The Track A proposal assumes new users know nothing (Q31), so this is the normal first-session path, not an edge case.
- **P2c needs a starting rank.** A1 sets "starting frequency rank" from a 10-question placement check, but the schema has no column for it (§9, finding F1).
- **P3c, P4, P5 grading.** All route through the same NFC-normalize-then-compare-to-`accepted_answers` rule. It is a pure function with no state, so on the structure chart it is a shared leaf module, not a bubble.
- **P4 and P5 need sentences that contain a given word.** The origin draft's `sentences` table has no link to `vocabulary`, so the query "sentences containing studied words" has nothing to join on (finding F2).
- **P7 is asynchronous end to end.** P7b publishes an event and returns; P7c runs when the result event arrives. P7 never waits on the LLM, which is what keeps Q58 true.
- **P1, P6, P8** stay at one level: each is a single slice with one purpose.

---

## 5. Structure charts

### 5.1 P2 as a transaction center

P2 has three independent input streams that don't transform into each other, then a dispatch decision (the mix), then one output. That is a transaction center, implemented as one dispatcher with three peer fetchers rather than one long call chain.

```mermaid
flowchart TB
    Main["build_session"]
    Main --> GetDue["get_due_reviews"]
    Main --> GetSlow["get_slow_reflex_words"]
    Main --> GetFresh["get_fresh_discovery_words"]
    Main --> Assemble["assemble_queue_40_30_30"]
    Main --> Present["present_batch"]
    Present --> Media["attach_audio_image"]
    Present --> Grade["grade_answer"]
    Grade --> Normalize["nfc_normalize"]
    Grade --> Record["record_review_outcome"]
```

Couples are plain data: lists of `word_id`, a `language_code`, the learner's raw submitted string. No flag controls another module's behaviour, so the chart has no control coupling.

### 5.2 The boundary interface (PX)

This chart is what the Track A proposal asked for when it said the Track A ↔ Track B contract "should be nailed down and treated as frozen" (§2, "Known seam"). Names are proposals, not decisions.

```mermaid
flowchart TB
    PX["Immersion public interface"]
    PX --> F1["get_studied_pool<br/>user_id, language_code -> word_ids"]
    PX --> F2["get_custom_deck_pool<br/>user_id, deck_id -> word_ids"]
    PX --> F3["record_review_outcome<br/>user_id, word_id, outcome"]
    PX --> F4["record_reflex_stats<br/>user_id, word_id, avg_reflex_ms, is_struggling"]
    PX --> F5["add_to_study_deck<br/>user_id, word_id"]
    PX --> F6["get_slow_reflex_words<br/>user_id, language_code, limit -> word_ids"]
```

---

## 6. Data dictionary

Only items Track A reads or writes. "Owner" is the module that should write the item under the proposed interface; "As documented" is who the proposals currently say writes it.

| Data item | Table | Owner (proposed) | As documented | Read by |
| :--- | :--- | :--- | :--- | :--- |
| `fsrs_state`, `stability`, `difficulty`, `due_at` | `user_word_progress` | Immersion | Immersion; **and** Track B (`reflex_arena.md` §9: submit "updates … Track A FSRS") | P2; Track B profile stats |
| `avg_reflex_ms` | `user_word_progress` | Immersion, set through F4 | Track B (origin B5) | P2 |
| `is_struggling` flag | none | — | computed per word at submit (`reflex_arena.md` §6.1); **no stored home** | P2 (slow slice); Track B "Vocab Recovery" |
| `last_seen_image_ids` | `user_word_progress` | Immersion | Immersion (P3); Track B also rotates images (origin B4) | P3; Track B |
| `frequency_rank`, `is_visualizable`, `accepted_answers`, `audio_url` | `vocabulary` | Content ETL | Content ETL | P2, P3, Track B |
| `grapheme_count`, `effort_units`, `context_hint`, `pos` | `vocabulary` | Content ETL | Content ETL (`reflex_arena.md` §2–3) | P5 (`pos`); Track B |
| `target_sentence`, `chunks_json`, `cached_grammar_note` | `sentences` | Content ETL | Content ETL | P4, P5 |
| `extracted_vocab_ids`, `cultural_notes_json`, `quiz_json`, `is_public` | `user_custom_decks` | Immersion (P7) | Immersion | P7; Track B via F2 |
| `questions_json`, topic log | `daily_culture_drills`, `daily_topic_history` | Content worker (cron) | Content worker | P8 |
| placement rank, focus track | **none** | Immersion | not stored anywhere | P1, P2 |
| word ↔ sentence link | **none** | Content ETL | not stored anywhere | P4, P5 |
| `active_target_locale`, `native_language`, `ja_input_mode` | `profiles` (unbuilt) | Identity | Identity | P1–P8 read the first two |

The first row is the one that matters most: two modules are documented as writing the same columns.

---

## 7. The Track A ↔ Track B boundary: six flows

Every flow below comes from a cited passage. Direction is who needs the data.

| # | Flow | Direction | Source | Documented as | Proposed couple | Contract defined? |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Studied pool ("Learned & Unlocked", Closed pool) | A → B | origin B1; `reflex_arena.md` §6.2 | Track B reads `user_word_progress` | `get_studied_pool(user_id, language_code)` | **No.** "Unlocked" is never defined: which FSRS states count as studied? |
| 2 | Custom-deck pool ("Song / Custom Decks") | A → B | origin B1, A7 "Push to Reflex Arena" | Track B reads `user_custom_decks.extracted_vocab_ids` | `get_custom_deck_pool(user_id, deck_id)` | Yes — a list of word ids |
| 3 | Review telemetry to FSRS | B → A | `reflex_arena.md` §6.2, §9; origin B5 | Track B writes FSRS state | `record_review_outcome(user_id, word_id, outcome)` | **No.** No source maps reaction time, deletions or skips onto an FSRS rating (Again/Hard/Good/Easy) |
| 4 | Per-word reflex speed and struggle flag | B → A | origin A2, B5; `reflex_arena.md` §6.1 | Track B writes `avg_reflex_ms` | `record_reflex_stats(user_id, word_id, avg_reflex_ms, is_struggling)` | Partly — `avg_reflex_ms` has a column; `is_struggling` does not |
| 5 | "Add to Track A Study Deck" (Open-pool opt-in) | B → A | `reflex_arena.md` §6.2 | unspecified | `add_to_study_deck(user_id, word_id)` | Yes — creates a New-state row |
| 6 | Slow-reflex words for the queue | B → A (read back) | origin A2 | P2 reads `avg_reflex_ms` | `get_slow_reflex_words(user_id, language_code, limit)` | Partly — "slow" is defined only by the rolling-median rule in §6.1 |

Two mode rules constrain these flows, both from `reflex_arena.md` §6:

- **Arithmetic never touches Track A.** It is excluded from struggling detection and FSRS (flows 3, 4, 6 do not fire).
- **Ranked never alters FSRS or word selection.** Flows 3 and 4 fire only for Unranked Closed pools and Endless Closed pools (and Open pools only after the opt-in in flow 5). `reflex_arena.md` §9 step 3 says the submit handler "updates … Track A FSRS" without that condition; §6.2's table is the stricter and more specific statement, so §9 should be read as conditional on mode. That is a small inconsistency inside the Track B proposal, flagged as O4.

---

## 8. Cohesion, coupling, and the answer

**Inside Track A:** P1–P8 are functionally cohesive — each does one named A-feature. Their couples are word-id lists, language codes and raw answer strings. That matches what `architecture.md` promises for vertical slices.

**At the boundary:** as the proposals are written, flows 1, 3, 4 and 6 are **common coupling** — two modules reading and writing the same `user_word_progress` rows. Flow 3 is the sharpest: Track B's submit handler would write FSRS state that Track A's `py-fsrs` logic owns, and `architecture.md`'s rule against reaching into another module's internals forbids exactly that.

**Answer to §0.** Every one of the six flows can be a plain function call (§5.2), so none *requires* shared-table access, and the boundary can be made data-coupled. The documents don't do that yet: they describe table access. And flows 1 and 3 can't be turned into function signatures at all until two rules are defined — what "studied" means and how reflex telemetry becomes an FSRS rating. So the question comes back **"yes, with two blockers."**

The first draft of this document found one coupling point (`avg_reflex_ms`). Including Track B's proposal turns that into six flows, because Track B's profile page, struggle detection, opt-in deck and submit handler all need Track A state. The earlier count was too low because Track B's own proposal wasn't in the model.

---

## 9. Findings against the schema and specs

These are places where the models above don't connect to the documents as written. Each cites what was checked; "no column found" means none in the 10-table list in the origin draft plus the additions in `reflex_arena.md` §2–3 and §8.2.

| # | Finding | Evidence |
| :-: | :--- | :--- |
| F1 | **No home for per-user, per-language Track A state.** A1's starting frequency rank and A2's chosen Focus Track have no column. `profiles` holds one `active_target_locale`, not per-language settings. | `profiles` columns in origin §6; Track B adds only `longest_streak`, `ja_input_mode` |
| F2 | **No word ↔ sentence link.** A4 and A5 query Tatoeba pairs "containing studied words", but `sentences` has no reference to `vocabulary`. For unspaced languages (Japanese) a text search is not a substitute. | origin §6 tables 3 and 5 |
| F3 | **`is_struggling` has no stored home**, yet Track B's "Graduated Words" stat needs the history of flagged-then-cleared words. `sprint_runs` stores aggregates and `missed_word_ids`, not per-word reaction, deletion or skip records, and `user_word_progress` stores one `avg_reflex_ms`. | `reflex_arena.md` §8.2 says stats "compute on read" from those two tables |
| F4 | **Track B's profile reads Track A's table directly.** The "Vocab Recovery" panel (studied total, struggling count, graduated) is a read across the boundary with no function behind it. | `reflex_arena.md` §8.2 |
| F5 | **Mobile policy differs by track.** Track A hard-blocks mobile with a notice (Q34, Q50). The origin draft and `reflex_arena.md` §10 fall back to the native OS keyboard on mobile for Track B, with sign-off deferred to `pre_implementation_decisions.md` §10. | the three docs cited |
| F6 | **Who owns long-term review is unclear.** `track_a_initial_proposal.md` §1 says Track A stops at 1–2 day recall and sustained recall is Track B's job, while origin A2 makes Track A's queue 40% FSRS due reviews. | the two docs cited |

---

## 10. Open items and limitations

**Questions for the Track B collaborator and developers** (nothing here is decided):

- **O1.** Should `user_word_progress` be owned by `Immersion` with Track B writing only through F3–F5, as proposed above? The alternative is Track B writing the table directly, which is simpler but leaves flows 1, 3, 4, 6 as common coupling. This is the design choice the whole analysis turns on.
- **O2.** What does "unlocked" mean for the Closed pool (flow 1)? For example: any word with a `user_word_progress` row past the New state.
- **O3.** Where do the empty 30% slow-reflex slots go on a learner's first sessions — to fresh discovery, to due reviews, or are they left short?
- **O4.** Confirm `reflex_arena.md` §9 step 3 is conditional on mode per §6.2.
- **O5.** Does Pronunciation Studio (P6) update FSRS, and if so from what score?
- **O6.** How does an FSRS rating get derived from reflex telemetry (flow 3)? This needs to be stated before `record_review_outcome` can have a signature.
- **O7.** Per-word sprint telemetry: store it (new table) or drop "Graduated Words" from the V1 dashboard (F3)?
- **O8.** One mobile policy for the whole app, or a different one per track (F5)?

**Limitations of this document**

- It is a desk check against documents, not against running code. Per `AGENTS.md`, a thorough document that doesn't answer its question against reality is only a plausible artifact. Re-run this decomposition once P2 and P3 exist, and treat the boundary interface in §5.2 as proven only when Track B's first slice calls it.
- F1–F3 are claims about absence ("no column found"). They hold for the documents listed; a table added since would change them.
- `Layers 5–6` of the Track A discovery conversation (visual vocabulary, attention, measurement) remain open in `track_a_initial_proposal.md` and are not addressed here, nor is Track B's internal decomposition, the Content ETL, or the daily-cron worker.
