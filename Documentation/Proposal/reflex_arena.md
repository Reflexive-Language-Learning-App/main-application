# Reflex Arena (Track B) — Design & Scoring Proposal

**Status:** Proposal (Under Review)  
**Location:** `Documentation/Proposal/reflex_arena.md`  
**Related Docs:** `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/tech_stack.md`, `Documentation/Proposal/pre_implementation_decisions.md`

---

## 1. Purpose & Design Guardrails

Track B (**Reflex Arena**) is the timed active-recall sprint engine designed to build automaticity across all 10 Tier-1 languages. Every decision in this proposal follows two non-negotiable constraints:

1. **Genuine Learning Utility (Axiom 1):** Mechanics must reinforce real recall rather than working-memory tricks, skip-farming, or ambiguous guessing games.
2. **Scope Discipline & Free-Tier Stability (Axiom 4 & Axiom 6):** Zero-latency local typing feel (`0ms` auto-advance) paired with lightweight, stateless HTTP verification on $0-tier infrastructure (Render + Neon PostgreSQL).

---

## 2. Word Normalization: `grapheme_count` vs. `effort_units`

JavaScript's `.length` (UTF-16 code units) and Python's `len()` (code points) behave inconsistently across scripts. To separate visual display from physical typing work, `seed_language.py` pre-computes **two distinct integer columns** on every `vocabulary` row:

| Metric | Computation (Seed Time) | Used For |
| :--- | :--- | :--- |
| **`grapheme_count`** | Visual grapheme clusters (`regex \X` in Python; `Intl.Segmenter` in browser) | UI hints, blank-space rendering, and user-facing character-length filters (`2–4 chars`). |
| **`effort_units`** | Canonical typing effort per script family (excluding `Shift` modifiers) | Ranked scoring weights, skip penalties, and `ms_per_unit` speed normalization. |

### `effort_units` Rules by Script Family

| Script Family | `effort_units` Definition | Example | `grapheme_count` | `effort_units` |
| :--- | :--- | :--- | :---: | :---: |
| **Latin / Cyrillic / Arabic** | Grapheme count (`NFC`-normalized) | `café` / `كتاب` | `4` / `4` | `4` / `4` |
| **Hindi / Tamil** | Unicode code point count (`len(nfc_word)`) — base + matras + virama/pulli | `தமிழ்` / `नमस्ते` | `3` / `3` | `5` / `6` |
| **Korean** | Decomposed Hangul Jamo count (`NFD` Jamo) | `한국어` / `바나나` | `3` / `3` | `8` / `6` |
| **Japanese** | Canonical Kana count (Hiragana/Katakana) | `かさ` / `がっこう` | `2` / `4` | `2` / `4` |

*(Because leaderboards are strictly per-language, `effort_units` only needs to be fair within each language. Scoring Japanese by Kana count ensures Romaji IME and Direct JIS Kana players earn identical points for the same word.)*

---

## 3. Context Disambiguation & `context_hint` Pipeline

### 3.1 Preventing Ambiguous Prompts (Axiom 1)
* **Complete lexical words only:** Reflex Arena never prompts isolated bare Kanji (single-character study belongs in Track A's Script Primer).
* **Sense-keyed vocabulary identity:** Entries are keyed by `(language_code, target_word, reading, sense_tag)` rather than `target_word` alone, separating homographs such as `辛い` (*karai* / spicy) and `辛い` (*tsurai* / painful).
* **True synonyms:** If two target words are genuinely interchangeable for the same prompt with no clean 1–2 word distinction, do **not** invent a fake hint—either include both in `accepted_answers` or keep only the higher-frequency word in the Ranked pool.

### 3.2 Automated `context_hint` & POS Seeding (`seed_language.py`)
Most words (`umbrella`, `apple`, `sleep`) are unambiguous and keep `context_hint = NULL` to avoid visual clutter. Hints are generated offline in **3 automated passes** ($0 runtime cost):

1. **Collision Detection:** After loading the Top 5,000 words (`wordfreq` + `Kaikki.org`), group rows by identical `primary_english_gloss`, identical `target_word` with differing readings (homographs), or identical `reading` with differing meanings (homophones). Only colliding rows (~5–15% of the pool) receive a `context_hint`.
2. **Deterministic Kaikki Extraction (~80% of collisions):**
   * Extract `pos` (`noun`, `verb`, `adj`, `adv`) directly from Kaikki JSONL.
   * Pull domain tags from `senses[].topics` / `senses[].tags` and parenthetical qualifiers inside `glosses` (e.g., `"(of a flavor) spicy"` $\rightarrow$ `"flavor"`, `"bank (financial institution)"` $\rightarrow$ `"finance"`).
   * Normalize academic Wiktionary labels (e.g., `"gastronomy"` $\rightarrow$ `"food"`) via a static lookup table and enforce a strict `<= 2 words / 20 chars` cap.
3. **Offline Local LLM Backfill (~20% of collisions):** For remaining colliding senses lacking structured Kaikki metadata, run a one-time offline batch through the local Ollama model outputting strict Pydantic JSON (`{"context_hint": "speed"}` vs. `{"context_hint": "time"}`).

### 3.3 UI Placement & Schema Impact
A timed sprint card must be scannable in `< 150ms`, so `context_hint` is strictly a 1–2 word micro-pill—never a full sentence:

| Surface / Modality | Display Rule |
| :--- | :--- |
| **Text Mode** | Primary prompt large & centered (e.g., **spicy**). Small muted pills underneath: `[adj]` `taste` *(rendered only when `context_hint` is non-null; add a `3 chars` pill only if synonyms still collide)*. |
| **Image Mode** | **No `context_hint` by default**—the image itself disambiguates. Optional tiny `[pos]` pill only if a noun/verb image is ambiguous. |
| **Audio Mode** | Grades on the **phonetic reading** so homophones (e.g., `はし`) never fail unfairly. No hint during playback; show the full sense (`橋 · はし — bridge`) on the post-answer / skip reveal. |
| **Skip Reveal & Track A Cards** | Full disambiguated form: `辛い（からい）— spicy (taste)`. |

**Schema additions on `vocabulary`:** `pos VARCHAR(16)` and `context_hint VARCHAR(24) NULL`.

---

## 4. Japanese Input Toggle (Romaji IME vs. Direct JIS Kana)

Users select their Japanese input mode before a sprint starts (locked during Ranked runs; persisted via `ja_input_mode` on their profile):

1. **Romaji IME (Default):** Uses `wanakana.toKana(input, { IMEMode: true })`.
   * **Trailing `ん` (`n`) handling:** Auto-match trailing `"n"` when the target ends in `ん` and no longer valid prefix exists (and document `nn = ん` in the Script Primer).
   * **Katakana ergonomics:** Automatically switch `wanakana` to Katakana (or normalize Katakana $\leftrightarrow$ Hiragana during grading) when the target is Katakana so users never hold `Shift` or toggle `Caps Lock` mid-sprint. Document `-` $\rightarrow$ `ー` for long vowels.
2. **Direct JIS Kana:** Bypasses `wanakana` and intercepts physical keys via `event.code` using an **ANSI-adapted JIS Kana map**.
   * **ANSI remapping:** Explicitly remap the 2 physical JIS-only keys (`ろ` / `IntlRo` and `ー` / `IntlYen`) onto standard ANSI keys (e.g., `Backslash` / `Minus`) and render the exact same ANSI layout on the dual-legend virtual keyboard.

---

## 5. Ranked Scoring, `Accuracy %`, and `Tab`-Skip Penalty

### 5.1 IME-Safe `Typing Accuracy %`
Under auto-advance, intermediate IME characters are not errors. Accuracy is therefore measured via **`deleted_units`** (characters removed via Backspace, Delete, or `Ctrl+A` $\rightarrow$ Delete):

```math
\text{Typing Accuracy} = \frac{\text{solved\_units}}{\text{solved\_units} + \text{deleted\_units}}
```

* **Japanese Romaji smoothing:** Deleting a committed Kana counts as `1.0` deleted unit; deleting an uncommitted Latin consonant in the `wanakana` buffer counts as `0.5` deleted units. This keeps Romaji and Direct JIS Kana aligned without making consonant slips free.

### 5.2 Proportional `Tab`-Skip Penalty (Two-Layer Defense)
In Ranked sprints, pressing `Tab` triggers:
1. **Mandatory `1.0s` Answer-Reveal Lockout:** Briefly displays the correct answer before advancing (prevents rapid skip-spam and supports Axiom 1).
2. **Proportional Score Deduction (Backend-Enforced):**

```math
\text{skip\_penalty} = \max\big(2,\; \lceil 0.5 \times \text{word.effort\_units} \rceil\big)
```

*(In Unranked / Endless modes, keep the answer reveal with no score deduction.)*

### 5.3 Primary Ranked `Net Score` & Tie-Breaker Chain

```math
\text{Net Score} = \max\Big(0,\; \text{round}\big((\text{solved\_units} \times \text{Typing Accuracy}) - \sum \text{skip\_penalties}\big)\Big)
```

If two runs tie on `Net Score`, break ties in order:
1. Higher `Typing Accuracy %`
2. Fewer `Skips`
3. Higher `Words Solved`
4. Earlier `created_at` timestamp

---

## 6. Struggling-Word Detection & Mode Repetition Rules

Struggling-word detection is mathematically independent from `Net Score`, but consumes the exact same per-word telemetry (`word_id`, `effort_units`, `reaction_ms`, `deleted_units`, `is_skipped`).

### 6.1 Personal Rolling Baseline Formula
Rather than comparing learners against an artificial native-speaker dataset, maintain a **separate rolling median** (over the user's last 50 solved words) per `(language_code, modality)`:

```math
\text{ms\_per\_unit} = \frac{\text{reaction\_ms}}{\text{effort\_units}}
```

*(Separating Audio into its own rolling median naturally absorbs clip playback duration without producing negative values when fast users type mid-clip.)*

A word is flagged **`is_struggling = true`** if **any** of the following triggers fire:
* **Skipped** (`Tab`)
* **Heavy backspaces:** $`\text{deleted\_units} \ge \max(2,\; \lceil 0.3 \times \text{effort\_units} \rceil)`$
* **Slow recall:** $`\text{ms\_per\_unit} > 1.5 \times \text{user\_rolling\_median}`$ *(active after a **15-word cold-start** per `(language, modality)`; before 15 words, only Skips and Heavy Backspaces flag)*

**Mode Exclusion:** **Arithmetic Mode is strictly excluded** from vocabulary struggling detection and Track A FSRS (math hesitation is not vocabulary failure).

### 6.2 Repetition Rules by Mode

| Mode | Intra-Session Re-Queue (1–2 Batches Later) | Cross-Session FSRS / Future Weighting |
| :--- | :--- | :--- |
| **Ranked** *(Open Dictionary)* | **No (strictly forbidden)** | **No** *(never alters Ranked word selection)* |
| **Unranked Timed** *(Closed / Studied Pool)* | **No** | **Yes** — feeds Track A FSRS + higher future unranked weight |
| **Unranked Timed** *(Open Dictionary)* | **No** | **Opt-in only** — post-sprint 1-click *"Add to Track A Study Deck"* |
| **Endless** *(Closed / Studied Pool)* | **Yes** — re-queue skipped/struggled words 1–2 batches later *after revealing the answer* | **Yes** — checkpoints telemetry every ~15–20 words |
| **Endless** *(Open Dictionary)* | **Optional toggle** *(off by default)* | **Opt-in only** at session end |

---

## 7. Rolling Prefetch, Sprint Durations & Endless Mode

* **Rolling Batch Prefetch:** Fetch **30 words** per batch and trigger the next fetch at a flat low-water mark (`remaining <= 15` words). Preload images/audio only for the next **5–8 words** in the queue to conserve mobile data and Cloudflare R2 Class B operations.
* **Ranked Batch Binding:** Every `/next-batch` call in Ranked mode is bound to `(session_id, batch_index)` so players cannot re-roll batches to cherry-pick short words.
* **Durations:** Keep `30s` and `60s` as core timed durations. Add **Endless (Zen / Practice)** as an unranked mode that checkpoints telemetry to the backend every ~15–20 words (and on exit) so tab closes never lose FSRS progress.

---

## 8. Leaderboards & Private Profile / Stats Dashboard

### 8.1 10 Language Leaderboards (Zero Fragmentation)
* **10 Leaderboard Pages total** (1 per language).
* **Official Curated Presets only:** Default tab is **`60s Standard`** (Top 2,000 Open pool, Text + Image), with 2–3 optional preset tabs (e.g., `60s Audio`, `30s Blitz`). Custom configs (char-length filters, Closed Studied pool, `120s`, Arithmetic, Endless) are strictly **Unranked / Personal Best**.
* **Row-Level Transparency:** Clicking any leaderboard row opens a **View Details** modal showing `Net Score`, `Words Solved`, `Typing Accuracy %`, `Skips`, `Sec/Word`, input mode (e.g., Romaji vs. JIS Kana), and date.

### 8.2 Private Profile / Stats Dashboard (Replaces Public "Most Improved")
The early idea of a public "Most Improved" (7-day delta) leaderboard tab is **cut** because it is trivially gamed via sandbagging. Instead, progress tracking lives on the user's private Profile / Stats dashboard per language:

* **7-Day Recall Trend:** Percentage change in `ms_per_unit` and average `Net Score` (last 7 days vs. prior 7 days, gated behind `>= 3` runs).
* **Personal Bests (PBs):** Best `Net Score`, `Typing Accuracy %`, and `Words Solved` across all Ranked presets and Unranked modes (`120s`, `Arithmetic`, `Endless`).
* **Current Reflex Baseline:** Live rolling median `ms_per_unit` per modality, rolling accuracy, and skip rate.
* **Vocab Recovery (Track A $\leftrightarrow$ Track B):** Total studied words, currently `Struggling` count, and **Graduated Words** (previously flagged words now solved cleanly under `1.5×`).
* **Habit & Volume:** `current_streak`, `longest_streak`, total sprints, and total `effort_units` typed.

**Minimal Schema Additions:** Add `longest_streak` and `ja_input_mode` to `users`/`profiles`, plus an optional lightweight `user_modality_baselines` cache table `(user_id, language_code, modality, rolling_median_ms_per_unit, sample_count, updated_at)`. All other stats are queried directly from append-only `sprint_runs` and `user_word_progress`.

---

## 9. Wire Contract & Authoritative Anti-Cheat (Resolves §1 & §2)

To preserve `0ms` local auto-advance without WebSocket fragility on $0-tier hosting, Reflex Arena uses **Option C: End-of-Sprint Event Log Submission** with authoritative server recomputation:

1. **`POST /sprints/start`**: Server creates a `sprint_session` row with `session_id`, `started_at = NOW()`, `expires_at = NOW() + duration + 2.5s` (tight network grace window), and issues the first 30-word batch.
2. **During Sprint (Client):** Local `0ms` auto-advance; records `[{word_id, typed_answer, reaction_ms, deleted_units, is_skipped}]` plus compact inter-keystroke interval statistics in memory.
3. **`POST /sprints/{session_id}/submit`**: Server validates and recomputes everything:
   * Session exists, belongs to the authenticated user, has not already been submitted (idempotent; blocks replay attacks), and `NOW() <= expires_at`.
   * `sum(reaction_ms) <= duration + 500ms`.
   * Every `word_id` was issued in this `session_id` and `typed_answer` matches `accepted_answers` (`NFC`-normalized).
   * **Plausibility & Cadence Checks:** Reject/flag runs exceeding realistic unit-speed ceilings (e.g., `> 20 effort_units/sec` or median `reaction_ms < 250ms`) or showing robotic, near-zero-variance inter-keystroke intervals.
   * Server independently calculates `Net Score`, `Typing Accuracy %`, `Skips`, and `is_struggling` flags, writes the append-only `sprint_runs` row, and updates Track A FSRS.
