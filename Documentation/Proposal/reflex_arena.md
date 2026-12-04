# Reflex Arena (Track B) — Design & Scoring Proposal

> **Status:** Proposal (Reviewed; pending promotion to `Implementation/` when Milestone 2 begins)  
> **Location:** `Documentation/Proposal/reflex_arena.md`  
> **Date:** 2026-12-04  
> **Aligned With:** `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/architecture.md`, `Documentation/Foundational/tech_stack.md`

---

## 1. Purpose & Scope

This proposal defines the concrete mechanics, word normalization, disambiguation, scoring math, struggling-word detection, leaderboard rules, and submission/anti-cheat wire contract for **Track B (Reflex Arena)** and its connected **Track C** profile/leaderboard surfaces.

---

## 2. Word Normalization: `grapheme_count` vs. `effort_units`

JavaScript `.length` (UTF-16 code units) and Python `len()` (code points) must **never** be used interchangeably for UI display and scoring across multi-script languages. Every `vocabulary` row stores two pre-computed integers generated during `seed_language.py`:

| Column | Purpose | Computation Rule |
| :--- | :--- | :--- |
| **`grapheme_count`** | UI display, blank slots, and user-facing character-length filters (`2–4 chars`). | True visual grapheme clusters (`Intl.Segmenter` in browser; `regex \X` in Python). |
| **`effort_units`** | Internal scoring weight and latency normalization (`ms_per_unit`). | Canonical typing effort per script family (modifiers like `Shift` are not counted):<br>• **Latin / Cyrillic / Arabic:** Grapheme count (`NFC`-normalized)<br>• **Hindi / Tamil:** Unicode code point count (`len(nfc_word)`, capturing base + matras + virama/pulli)<br>• **Korean:** Decomposed Hangul Jamo count (`NFD` Jamo; e.g., `한국어` = 8, `바나나` = 6)<br>• **Japanese:** Canonical Kana count (Hiragana/Katakana characters; e.g., `かさ` = 2, `がっこう` = 4) |

Because leaderboards are strictly per-language, `effort_units` guarantees fairness *within* each language regardless of word-length RNG and avoids runtime string-segmentation overhead during sprints.

---

## 3. Context Disambiguation & Multi-Script Input Rules

### 3.1 Preventing Ambiguous Prompts (Axiom 1)
- **Complete lexical words only:** Reflex Arena never prompts isolated bare Kanji (single-character study belongs in Track A's Script Primer).
- **Sense-keyed vocabulary identity:** Entries are keyed by `(language_code, target_word, reading, sense_tag)` rather than `target_word` alone, separating homographs such as `辛い（からい / spicy）` and `辛い（つらい / painful）`.
- **Micro-disambiguators:** Ambiguous prompts include an optional `context_hint` (1–2 word domain tag) and a compact Part-of-Speech badge (e.g., `fast (speed) [adj]` vs. `early (time) [adj]`).
- **Audio & synonym collisions:** Audio-mode prompts grade against the **phonetic reading** (or pair with a category/image cue) so homophones like `はし` do not become guessing games. Text-mode prompts either accept true interchangeable synonyms in `accepted_answers` or display a character-length hint alongside `context_hint`.

### 3.2 Japanese Romaji vs. Direct JIS Kana Toggle
- The user selects **Romaji IME** (default, via `wanakana`) or **Direct JIS Kana** (`event.code` layout map bypassing `wanakana`) prior to starting a sprint; the mode is locked during a Ranked run and displayed in the leaderboard **View Details** modal.
- Because `effort_units` uses canonical Kana count, both modes earn identical points per word (preventing Romaji keystroke inflation).
- **Required implementation safeguards:**
  1. **Trailing `ん` (`n`) handling:** Auto-match trailing `n` under auto-advance when the target ends in `ん` and no longer valid prefix exists (in addition to `nn`).
  2. **Katakana ergonomics:** Automatically switch `wanakana` to Katakana when the prompt's target is Katakana (or normalize Katakana $\leftrightarrow$ Hiragana during grading) so learners never toggle `Caps Lock` mid-sprint.
  3. **ANSI-adapted JIS Kana map:** Remap the two extra physical JIS keys (`ろ`, `ー`) onto standard ANSI `event.code` keys (e.g., `Backslash` / `Minus`) and mirror that exact mapping on the dual-legend virtual keyboard.

---

## 4. Ranked Scoring Formula, Accuracy & `Tab`-Skip Penalty

### 4.1 IME-Safe `Typing Accuracy %`
Under zero-latency auto-advance (no submit button, and intermediate IME states are not errors), accuracy is measured via **deleted characters (`deleted_units`)** removed via Backspace, Delete, or clear-selection while typing a word:

$$	ext{Typing Accuracy} = rac{	ext{solved\_units}}{	ext{solved\_units} + 	ext{deleted\_units}}$$

- **Japanese Romaji smoothing:** Deleting a committed Kana counts as `1.0` deleted unit; deleting an uncommitted Latin consonant in the Romaji buffer counts as `0.5` deleted units.
- **Skips are tracked separately** from `Typing Accuracy` so players can distinguish spelling/typing slips from unknown vocabulary.

### 4.2 `Tab`-Skip Penalty (Ranked)
Every `Tab` skip in a Ranked sprint applies a two-layer defense against skip-farming while upholding Axiom 1:
1. **Mandatory `1.0s` answer-reveal lockout:** Pressing `Tab` flashes the correct answer for `1.0s` before advancing, blocking rapid skip spam and reinforcing recall.
2. **Proportional unit deduction:** Each skip deducts `max(2, ceil(0.5 * word.effort_units))` on the backend.

*(In Unranked and Endless modes, the answer reveal remains active for learning, with no score deduction.)*

### 4.3 Primary Ranked `Net Score` & Tie-Breaker
$$	ext{Net Score} = \max\Big(0,\; 	ext{round}ig((	ext{solved\_units} 	imes 	ext{Typing Accuracy}) - \sum 	ext{skip\_penalties}ig)\Big)$$

**Tie-Breaker Chain** (never collapses on fixed timers):
1. Higher `Typing Accuracy %`
2. Fewer `Skips`
3. Higher `Words Solved`
4. Earlier `created_at` timestamp

---

## 5. Struggling-Word Detection & Repetition Loop (Track B $ightarrow$ Track A)

Scoring and struggling-word detection are **mathematically independent** but consume the exact same per-word telemetry (`word_id`, `effort_units`, `deleted_units`, `is_skipped`, `reaction_ms`).

### 5.1 Personal Rolling-Median Formula
No native-speaker baseline is required. Each user maintains a rolling median of `ms_per_unit = reaction_ms / effort_units` over their last **50 solved words**, tracked separately per `(language_code, modality)`.
- **Cold-start rule:** Until `sample_count >= 15` in a `(language_code, modality)`, only Skips and Heavy Backspaces trigger the flag.
- **Struggle triggers (any of the 3):**
  1. `is_skipped == true`
  2. Heavy backspaces: `deleted_units >= max(2, ceil(0.3 * effort_units))`
  3. Slow recall: `ms_per_unit > 1.5 * user_rolling_median`
- **Modality scope:** Applies to `Text`, `Image`, and `Audio` (each using its own rolling median). **Arithmetic mode is explicitly excluded** from vocabulary FSRS so mental-math hesitation never pollutes word review queues.

### 5.2 Mode-Specific Repetition Rules

| Mode | Intra-Session Re-Queue (1–2 Batches Later) | Cross-Session FSRS / Future Weighting |
| :--- | :--- | :--- |
| **Ranked** *(Open Dictionary)* | **Never** | **Never alters Ranked selection** |
| **Unranked Timed** *(Closed / Studied Pool)* | No | **Yes** — feeds Track A FSRS + higher future unranked weight |
| **Unranked Timed** *(Open Dictionary)* | No | **Opt-in only** (*"Add to Track A Study Deck"* on post-sprint screen) |
| **Endless** *(Closed / Studied Pool)* | **Yes** — re-queues missed/struggled words 1–2 batches later *after revealing the answer* | **Yes** — checkpoints telemetry every ~15–20 words |
| **Endless** *(Open Dictionary)* | Optional toggle (off by default) | **Opt-in only** at session end |

---

## 6. Sprint Durations, Endless Mode & Rolling Pre-Fetch

- **Core timed durations:** `30s` and `60s` (with `120s` available as an unranked option).
- **Endless (Zen / Practice) mode:** Strictly unranked; checkpoints per-word telemetry to the backend every ~15–20 words and on exit so FSRS updates are never lost on tab close.
- **Rolling batch pre-fetch:** Replaces the fixed 60-word cap. The backend serves **30-word batches**; the client fetches the next batch in the background at a flat low-water mark (`remaining <= 15` words) and preloads image/audio media only for the next **5–8 words** in the queue. For Ranked runs, batch fetches are bound to `(session_id, batch_index)` to prevent cherry-picking.

---

## 7. Leaderboards & Private Profile Stats (Track C Integration)

### 7.1 Ten Language Leaderboards (Anti-Fragmentation)
- **10 leaderboard pages total** (1 per Tier-1 language) — never split into separate pages per modality $	imes$ duration.
- **Official Curated Presets only:** Each language page defaults to **`60s Standard`** (`Top 2,000` pool, `Text + Image`) with at most 2–3 curated preset filter tabs (e.g., `60s Audio`, `30s Blitz`). Custom configs, character-length filters, Closed Studied-only pools, Arithmetic, and Endless are **Unranked / Personal Best only**.
- **Transparency:** Clicking any leaderboard row opens a **View Details** modal displaying `Net Score`, `Words Solved`, `Typing Accuracy %`, `Skips`, `Sec/Word`, preset/modality, input mode (e.g., `Romaji` vs. `JIS Kana`), and timestamp.

### 7.2 Private Profile / Stats Dashboard (Replaces Public "Most Improved")
The public "Most Improved (7-Day Delta)" leaderboard tab from `initial Idea.md` is **cut** to eliminate sandbagging and scope bloat. Improvement tracking moves to each user's private per-language Profile/Stats view:
- **7-Day Recall Trend:** Percentage change in `ms_per_unit` and average `Net Score` (last 7 days vs. prior 7 days, shown once `>= 3` runs exist in the window).
- **Personal Bests (PBs):** Best runs across both Ranked presets and Unranked modes (`120s`, `Arithmetic`, `Endless`).
- **Current Reflex Baseline:** Live rolling median `ms_per_unit` per modality, rolling accuracy, and skip rate (backed by a lightweight `user_modality_baselines` cache table).
- **Vocab Recovery (Track A $\leftrightarrow$ B):** Studied word count, currently flagged `Struggling` count, and **Graduated Words** (previously flagged words now solved cleanly below `1.5×`).
- **Habit & Volume:** `current_streak`, `longest_streak`, total sprints, and total `effort_units` typed.
- **Minimal `profiles` additions:** `longest_streak` and `ja_input_mode` (`romaji` | `jis_kana`); all trend/PB metrics compute on read from append-only `sprint_runs` and `user_word_progress`.

---

## 8. Wire Contract & Layered Anti-Cheat (Resolves Decisions §1 & §2)

Reflex Arena uses **local 0ms grading** paired with a **single end-of-sprint event-log submission (`POST`)** and **authoritative server recomputation** — avoiding per-keystroke network latency and free-tier WebSocket fragility while preserving full per-word telemetry (and remaining extensible to compact keystroke-interval arrays for post-V1 heatmaps).

1. **`POST /sprints/start`:** Server creates a `sprint_session` row with `session_id`, `started_at = NOW()` (Postgres server time), `expires_at = NOW() + duration + 2.5s` (tight network grace window), and issues Batch 0 (30 words). Subsequent `/next-batch` calls are logged against the same `session_id`.
2. **Client Sprint Loop:** Grades locally (`NFC`-normalized) at 0ms, logging `{word_id, typed_answer, reaction_ms, deleted_units, is_skipped}` per word plus inter-keystroke interval summary stats.
3. **`POST /sprints/{session_id}/submit`:** Server executes all checks before persisting an append-only `sprint_runs` row:
   - **Session & timing integrity:** Session exists, belongs to user, has not already been submitted (idempotent; blocks replay attacks), `NOW() <= expires_at`, and `sum(reaction_ms) <= duration + 500ms`.
   - **Answer & batch verification:** Every submitted `word_id` belongs to a batch issued for `session_id`, and `typed_answer` matches `accepted_answers` (`NFC`-normalized).
   - **Plausibility & cadence checks:** Rejects/flags runs exceeding a realistic unit-speed ceiling (e.g., `> 20 effort_units/sec` or median `reaction_ms < 250ms`) or exhibiting robotic, near-zero-variance inter-keystroke cadence.
   - **Authoritative calculation:** Server independently computes `Net Score`, `Typing Accuracy %`, `Skips`, and `is_struggling` flags (never trusting a client-computed score), persists `sprint_runs`, and updates `user_modality_baselines` and Track A FSRS.
