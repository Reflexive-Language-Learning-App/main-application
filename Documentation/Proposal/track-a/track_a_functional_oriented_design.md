# Track A — Function-Oriented Analysis & Design (FOA/FOD)

> **Status:** Proposal (analysis pass — desk-checked against the specs, no code written for it)
> **Owner:** Track A lead
> **Grounded in:** [`track_a_initial_proposal.md`](track_a_initial_proposal.md) (Track A constraints), [`../reflex_arena.md`](../reflex_arena.md) (Track B target design, with its **[V1]** / **[Later]** labels and decision register), [`../../Implementation/Reflex Arena — Initial Implementation, Spanish Pilot.md`](../../Implementation/Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) (Track B build ladder), [`../../Foundational/initial Idea.md`](../../Foundational/initial%20Idea.md) (origin feature set and 10-table schema — an early draft, so where the proposals disagree with it, the proposals win), [`../../Foundational/architecture.md`](../../Foundational/architecture.md), [`../../Foundational/project_axioms.md`](../../Foundational/project_axioms.md)
> **Baseline:** backend 89 tests and frontend 124 tests pass (run 2026-12-12; later commits are docs-only). `Immersion`, `ReflexArena`, `Content` and `Social` exist only as empty routing stubs (`Source-code/Backend/app/modules/*/routes.py`). Track B's ladder has Stages 1–2 specified in full and Stages 3–12 queued, so Track B items below are labelled by how settled they are.

## 0. Falsifiable question (per `AGENTS.md`)

`architecture.md` says a module may depend on another module's **public interface, never its internals**, and that features are function-oriented vertical slices. Track A and Track B are two of those modules. Track B's proposal now labels everything **[V1]** or **[Later]**, so the question can be asked against what Track B actually plans to ship first:

> **Which data flows cross the `Immersion` ↔ `ReflexArena` boundary in V1, and can every flow that crosses it, in V1 or later, be written as a call to a public function with plain-data parameters (data coupling) rather than shared-table access?**

The check is in **§8**. The short answer: **no flow is live in V1** (Track B's V1 is Spanish, Text, Open pool, with no FSRS write-back), four of the six are **[Later]**, one is tied to a button that "arrives with Track A", and one (custom-deck pool) is not in Track B's current docs at all. **All six can be function calls.** What V1 does decide is how Track B stores per-word results, which determines whether the later flows are cheap (§7, §9 F3).

This is a desk check against specs, not a running system. §10 says what that does and does not prove.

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

    TrackA -.->|"Later: studied pool, custom-deck pool"| TrackB
    TrackB -.->|"Later: review telemetry, study-deck adds"| TrackA
```

External entities and why each is there:

- **Learner** — the only human actor.
- **Identity** — supplies the authenticated `user_id` and the profile fields Track A reads (`active_target_locale`, `native_language`). The origin draft's schema puts those on `profiles`; today the migrations create only the identity tables (`user`, `oauth_account`, `accesstoken`, `refresh_token`), so `profiles` is unbuilt.
- **Content** — owns the seeded `vocabulary`, `sentences`, `word_images` tables and, per `architecture.md`, the async GenAI jobs behind the swappable `LLM_PROVIDER`. GenAI is never on a synchronous Track A request path (origin guardrail "No Live LLM Dictionary Lookups"; `track_a_initial_proposal.md` Q58).
- **Track B** — the sibling module. The two dotted arrows are the seam this document exists to pin down; they are dotted because none is live in Track B's V1. §7 breaks them into six flows and says when each becomes real.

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
        PX["PX Boundary interface<br/>(public functions;<br/>needed from the first cross-track flow)"]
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

**PX is new relative to the origin draft.** It is not a feature; it is the one place that owns `user_word_progress` writes and answers Track B. Every other process reaches FSRS state only through it. PX is not needed until the first cross-track flow is built (§7); Track A's own processes can write `user_word_progress` directly until then, as long as they are the only writers.

P6's output is drawn going nowhere because **no source says whether Pronunciation Studio updates FSRS**. The origin draft describes speaking practice and Levenshtein scoring only. Treating it as an FSRS writer would be an invented rule; it is left as open question O4 (§10).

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

- **P2d empty slow slice, for all of V1.** The 30% slow-reflex slice is fed by Track B's struggling-word detection, which Track B labels **[Later — needs Track A]** and explicitly does not compute in V1 (`reflex_arena.md` §6, decision #40). So until that ships, the slice is empty for *every* learner, not just new ones. No document says where those slots go. A rule is needed before P2 can be tested (open question O3); the Track A proposal assumes new users know nothing (Q31), so the 40/30/30 split cannot even apply on day one.
- **P2c needs a starting rank.** A1 sets "starting frequency rank" from a 10-question placement check, but the schema has no column for it (§9, finding F1).
- **P3c, P4, P5 grading.** All route through the same NFC-normalize-then-compare-to-`accepted_answers` rule. It is a pure function with no state, so on the structure chart it is a shared leaf module, not a bubble. Track B's Stage 1 builds the same rule (NFC, `toLocaleLowerCase`, accent-strict) as `src/lib/arena/grading.ts`, plus `effort.ts` and a shared parity fixture (`effort-vectors.json`). Whether Track A reuses that code, or has its own copy checked against the same fixture, is open (O9, finding F8).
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

This chart is what the Track A proposal asked for when it said the Track A ↔ Track B contract "should be nailed down and treated as frozen" (§2, "Known seam"). Names are proposals, not decisions, and none of these functions is needed by Track B's V1 (§7).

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

Only items Track A reads or writes. "Owner" is the module that should write the item under the proposed interface; "As documented" is who the proposals currently say writes it. **[V1]** / **[Later]** are Track B's own labels.

| Data item | Table | Owner (proposed) | As documented | Read by |
| :--- | :--- | :--- | :--- | :--- |
| `fsrs_state`, `stability`, `difficulty`, `due_at` | `user_word_progress` | Immersion | Immersion. Track B **[Later]** feeds it (`reflex_arena.md` §6.2: Closed Unranked and Zen "feeds Track A FSRS") | P2; Track B Profile dashboard **[Later]** |
| `avg_reflex_ms` | `user_word_progress` | Immersion, set through F4 | **Origin draft only** (Track B writes it). `reflex_arena.md` no longer mentions it: per-word speed there is `ms_per_unit` against a rolling median, computed from the per-word log | P2 (slow slice) |
| `is_struggling` | none stored | — | Computed per word **[Later]** (`reflex_arena.md` §6.1) from per-word results that V1 already logs (§6, #40) | P2 (slow slice); Track B "Vocab Recovery" **[Later]** |
| per-word sprint log (`word_id`, `typed_answer`, `reaction_ms`, `deleted_units`, `is_skipped`) | `sprint_runs` | ReflexArena | **[V1, Stage 4]** written at submit; storage form (JSONB vs child table) open (`reflex_arena.md` §14, Stage 4) | Track B; Track A **[Later]** via F4/F6 |
| `session_id`, `begin_at`, issued word ids | `sprint_session` | ReflexArena | **[V1, Stage 4]** | Track B only |
| rolling median `ms_per_unit` per `(user, language, modality)` | `user_modality_baselines` | ReflexArena | **[Later]**, optional cache | Track B only |
| `last_seen_image_ids` | `user_word_progress` | Immersion | Immersion (P3); Track B image rotation is **[Later — Stage 8]** | P3; Track B |
| `id` (stable word ID) | `vocabulary` | Content ETL | Proposed: UUIDv5 of language + lemma + part of speech + sense, frozen `pool_version = 1` (`reflex_arena.md` §14 #21, awaiting confirmation). §3.1 of the same doc gives a different basis (F7) | every process; `user_word_progress.word_id` |
| `frequency_rank`, `is_visualizable`, `accepted_answers`, `audio_url` | `vocabulary` | Content ETL | Content ETL | P2, P3, Track B |
| `grapheme_count`, `effort_units`, `context_hint`, `pos` | `vocabulary` | Content ETL | Content ETL (`reflex_arena.md` §2–3) | P5 (`pos`); Track B |
| `target_sentence`, `chunks_json`, `cached_grammar_note` | `sentences` | Content ETL | Content ETL | P4, P5 |
| `extracted_vocab_ids`, `cultural_notes_json`, `quiz_json`, `is_public` | `user_custom_decks` | Immersion (P7) | Immersion | P7 |
| `questions_json`, topic log | `daily_culture_drills`, `daily_topic_history` | Content worker (cron) | Content worker | P8 |
| placement rank, focus track | **none** | Immersion | not stored anywhere | P1, P2 |
| word ↔ sentence link | **none** | Content ETL | not stored anywhere | P4, P5 |
| `active_target_locale`, `native_language` | `profiles` (unbuilt) | Identity | Identity. Track B V1 assumes English as the learner's language and has no `native_language` (#19) | P1–P8 |
| `ja_input_mode`, `longest_streak` | `profiles` (unbuilt) | Identity | Track B only (`ja_input_mode` Stage 6, `longest_streak` with the **[Later]** dashboard) | not Track A |

---

## 7. The Track A ↔ Track B boundary: six flows

Every flow comes from a cited passage. "Track B status" uses Track B's own labels and stage numbers from its ladder; Stages 1–2 are specified in full, Stages 3–12 are queued, and "not staged" means Track B's backlog.

| # | Flow | Direction | Source | Track B status | Proposed couple | Contract defined? |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Studied pool ("Learned & Unlocked", Closed pool) | A → B | origin B1; `reflex_arena.md` §1.1, §6.2 | **[Later]**, "once Track A exists"; backlog, not staged. V1 pool accepts only `open` (#2) | `get_studied_pool(user_id, language_code)` | **No.** "Unlocked" is never defined: which FSRS states count as studied? |
| 2 | Custom-deck pool ("Song / Custom Decks") | A → B | origin B1, A7 "Push to Reflex Arena" | **Not in Track B's current docs** (origin draft only); not staged | `get_custom_deck_pool(user_id, deck_id)` | Track A side yes (a list of word ids); Track B has not accepted it |
| 3 | Review telemetry to FSRS | B → A | `reflex_arena.md` §6.2; origin B5 | **[Later]**; V1 "does not write FSRS" (§1.1, #40) | `record_review_outcome(user_id, word_id, outcome)` | **No.** No source maps reaction time, deletions or skips onto an FSRS rating (Again/Hard/Good/Easy) |
| 4 | Per-word reflex speed and struggle flag | B → A | `reflex_arena.md` §6.1; origin A2, B5 | **[Later]**; V1 logs the inputs only | `record_reflex_stats(user_id, word_id, ms_per_unit, is_struggling)` | Partly — `avg_reflex_ms` is origin-draft only, `is_struggling` has no column |
| 5 | "Add to Track A Study Deck" (Open-pool opt-in) | B → A | `reflex_arena.md` §6.2; Spanish pilot §4 | Button "arrives with Track A"; Stage 2's results screen shows the skipped-word review without it | `add_to_study_deck(user_id, word_id)` | Yes — creates a New-state row |
| 6 | Slow-reflex words for the queue | B → A (read back) | origin A2 | **[Later]**; depends on flow 4 | `get_slow_reflex_words(user_id, language_code, limit)` | Partly — "slow" is defined only by the rolling-median rule in §6.1 |

**Reading this table.** Track B's V1 (Stages 1–5) touches none of the six. Flow 5 is the earliest candidate, because the button is already planned for the results screen; flows 1, 3, 4, 6 wait for Track B's Later work, which is not yet staged.

Two mode rules from `reflex_arena.md` §6 constrain the flows once they exist:

- **Arithmetic never touches Track A.** It is excluded from struggling detection and FSRS (and is itself **[Later]**, #26).
- **Ranked never alters FSRS or word selection.** Flows 3 and 4 fire only for Unranked Closed pools and Zen Closed pools, and for Open pools only after the opt-in in flow 5.

---

## 8. Cohesion, coupling, and the answer

**Inside Track A:** P1–P8 are functionally cohesive — each does one named A-feature. Their couples are word-id lists, language codes and raw answer strings. That matches what `architecture.md` promises for vertical slices.

**At the boundary:** as the proposals are written, flows 1, 3, 4 and 6 are **common coupling** — two modules reading and writing the same `user_word_progress` rows. Flow 3 is the sharpest: Track B would write FSRS state that Track A's `py-fsrs` logic owns, and `architecture.md`'s rule against reaching into another module's internals forbids exactly that.

**Answer to §0.**
- **In V1, no flow crosses.** Track B's V1 has no FSRS write-back, no Closed pool, no struggling detection and no `user_modality_baselines`, so the boundary is empty and common coupling cannot occur yet.
- **Later, all six flows can be plain function calls** (§5.2), so none *requires* shared-table access.
- **Two blockers remain for the Later flows:** what "studied" means (flow 1) and how reflex telemetry becomes an FSRS rating (flow 3). They are not V1 blockers.

So the boundary can be kept data-coupled, but nothing forces the decision until the first Later flow is staged. The V1 decision that does matter is Track B's Stage 4 choice of how to store the per-word log: Track B's own rule is that V1 "only logs the per-word results so it can be computed retroactively" (§6), so a form that is hard to query would make flows 4 and 6 expensive later.

The two earlier versions of this analysis differed. The first found one coupling point (`avg_reflex_ms`); including Track B's proposal raised it to six flows; reading Track B's V1/Later labels and ladder shows five are not needed in V1 and one waits on a button.

---

## 9. Findings against the schema and specs

Places where the models above don't connect to the documents as written. "No column found" means none in the 10-table list in the origin draft plus the additions in `reflex_arena.md` §2–3, §8 and §9.2.

| # | Finding | Evidence |
| :-: | :--- | :--- |
| F1 | **No home for per-user, per-language Track A state.** A1's starting frequency rank and A2's chosen Focus Track have no column. `profiles` holds one `active_target_locale`, not per-language settings. | `profiles` columns in origin §6; Track B adds only `longest_streak`, `ja_input_mode` |
| F2 | **No word ↔ sentence link.** A4 and A5 query Tatoeba pairs "containing studied words", but `sentences` has no reference to `vocabulary`. For unspaced languages (Japanese) a text search is not a substitute. | origin §6 tables 3 and 5 |
| F3 | **Per-word telemetry is logged in V1, but its storage form is open.** The submit step writes the per-word log into `sprint_runs`, and struggling status is to be "computed retroactively". Whether that log is JSONB or a child table is an open Stage 4 question for Track B. For Track A it decides whether "Graduated Words" and flows 4 and 6 are a query or a scan. *(Narrowed from the earlier draft, which said per-word results had no store.)* | `reflex_arena.md` §6, §8 step 4, §14 (Stage 4 open) |
| F4 | **Track B's profile reads Track A's table directly.** The "Vocab Recovery" panel (studied total, struggling count, graduated) is a read across the boundary with no function behind it. It is **[Later]**. | `reflex_arena.md` §9.2 |
| F5 | **Mobile policy differs by track, but only from Track B's Stage 7.** Track A hard-blocks mobile (Q34, Q50). Track B settled that Ranked is open to OS keyboards with a per-run `input_method` (#6), delivered in Stage 7; its V1 is physical keyboard only, so there is no clash before then. | `reflex_arena.md` §10.5, §14 #6 |
| F6 | **Who owns long-term review is unclear.** `track_a_initial_proposal.md` §1 says Track A stops at 1–2 day recall and sustained recall is Track B's job, while origin A2 makes Track A's queue 40% FSRS due reviews. Track B now says its V1 does not write FSRS "because no FSRS exists yet", which assumes Track A owns it. | the two docs cited; `reflex_arena.md` §6 |
| F7 | **Word-ID basis differs inside Track B's proposal.** §3.1 keys vocabulary on `(language_code, target_word, reading, sense_tag)`; decision #21 proposes UUIDv5 of language + lemma + part of speech + sense. Track A is exposed to this: `user_word_progress.word_id` must survive a re-seed or learners lose their progress. | `reflex_arena.md` §3.1 vs §14 #21; `pre_implementation_decisions.md` §7 |
| F8 | **Shared pure rules will first exist inside Track B's folder.** Track B Stage 1 puts NFC grading, `effort_units` and the parity fixture under `src/lib/arena/`. Importing that from Immersion code would be the cross-module internal reach `architecture.md` forbids. | Spanish pilot §3 layout |
| F9 | **One vocabulary seed, two consumers.** Track B Stage 3 seeds the Spanish Top-2,000 with scope "`vocabulary` + pool membership only" (#28). Track A needs the same table plus `audio_url` and `is_visualizable`, which Track A's placeholder-content rule (Q57) allows to be empty at first. A second seed would fork the word IDs. | `reflex_arena.md` §12, §14 #28; `track_a_initial_proposal.md` Q57 |

---

## 10. Open items and limitations

**Questions for the Track B collaborator and developers** (nothing here is decided). Numbers are referenced from [`../implementation_proposal.md`](../implementation_proposal.md).

| # | Question | Needed by |
| :-: | :--- | :--- |
| O1 | Should `user_word_progress` be owned by `Immersion`, with Track B writing only through F3–F5 of §5.2? The alternative is Track B writing the table directly, which is simpler but leaves flows 1, 3, 4, 6 as common coupling. | Before the first cross-track flow |
| O2 | What does "unlocked" mean for the Closed pool (flow 1)? For example: any word with a `user_word_progress` row past the New state. | Track B's Closed pool (not staged) |
| O3 | Where do the empty 30% slow-reflex slots go: to fresh discovery, to due reviews, or left short? It applies to all of V1, not only first sessions. | Before P2 is tested |
| O4 | Does Pronunciation Studio (P6) update FSRS, and if so from what score? | Before P6 |
| O5 | How does an FSRS rating get derived from reflex telemetry (flow 3)? | Track B's Later FSRS write-back |
| O6 | Per-word sprint log: JSONB or child table (F3)? This is Track B's Stage 4 decision; Track A is asking for a queryable form. | Track B Stage 4 |
| O7 | One mobile policy for the whole app, or a different one per track (F5)? | Track B Stage 7 |
| O8 | Which word-ID basis is final: §3.1's tuple or #21's UUIDv5 inputs (F7)? | Track B Stage 3 / first seed |
| O9 | Where do shared pure rules (grading, parity vectors) live so both tracks use them without importing each other's internals (F8)? | Before Track A's first grading code |
| O10 | Spanish vocabulary seed: who owns it, and which column set (F9)? Likely `Content`, with Track B Stage 3 as the first consumer. | Track B Stage 3 |

*(Earlier drafts also asked whether Track B's submit handler updates FSRS for every mode. `reflex_arena.md` was since rewritten: its wire contract no longer mentions FSRS and V1 states it writes none, so that question is closed.)*

**Limitations of this document**

- It is a desk check against documents, not against running code. Per `AGENTS.md`, a thorough document that doesn't answer its question against reality is only a plausible artifact. Re-run this decomposition once P2 and P3 exist, and treat §5.2 as proven only when a Track B slice first calls it.
- Track B's Stages 3–12 are queued and its own doc says they are "detailed only when they become `next`". Everything in §7 about Track B beyond Stage 2 is therefore the most likely part of this document to go stale.
- F1, F2 and F9 are claims about absence ("no column found"); they hold for the documents listed, and a table added since would change them.
- `Layers 5–6` of the Track A discovery conversation (visual vocabulary, attention, measurement) remain open in `track_a_initial_proposal.md` and are not addressed here, nor is Track B's internal decomposition, the Content ETL, or the daily-cron worker.
