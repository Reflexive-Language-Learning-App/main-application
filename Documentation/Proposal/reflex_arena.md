# Reflex Arena (Track B) — Design & Scoring Proposal (Chat-Verified Edition)

> **Status:** Proposal (Under Review)
> **Location:** `Documentation/Proposal/reflex_arena.md`
> **Related Docs:** `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/tech_stack.md`, `Documentation/Proposal/pre_implementation_decisions.md`
> **Provenance note:** Sections 1–9 below are reconstructed directly and sequentially from the "Establishing Project Axioms and Documentation" Gemini chat export, matching the final canvas that chat actually produced. Sections 10–13 are clearly separated additions — open questions the chat itself left unresolved, this document's own suggestions, and an audit of where an earlier rewrite (the document pasted into this conversation) drifted from what the chat actually decided. Nothing in 1–9 should be read as containing editorial additions; nothing in 10–13 should be read as a settled decision.

---

## 1. Purpose & Design Guardrails

Track B (**Reflex Arena**) is the timed active-recall sprint engine designed to build automaticity across all 10 Tier-1 languages. Every decision in this proposal follows two non-negotiable constraints:

1. **Genuine Learning Utility (Axiom 1):** Mechanics must reinforce real recall rather than working-memory tricks, skip-farming, or ambiguous guessing games.
2. **Scope Discipline & Free-Tier Stability (Axiom 4 & Axiom 6):** Zero-latency local typing feel (`0ms` auto-advance) paired with lightweight, stateless HTTP verification on zero-dollar-tier infrastructure (Render + Neon PostgreSQL).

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

Because leaderboards are strictly per-language, `effort_units` only needs to be fair *within* each language — it does not need Tamil points to equal Spanish points. Scoring Japanese by Kana count ensures Romaji IME and Direct JIS Kana players earn identical points for the same word.

---

## 3. Context Disambiguation & `context_hint` Pipeline

### 3.1 Preventing Ambiguous Prompts (Axiom 1)
- **Complete lexical words only:** Reflex Arena never prompts isolated bare Kanji (single-character study belongs in Track A's Script Primer). A bare `生` carries over a dozen context-dependent meanings and readings.
- **Sense-keyed vocabulary identity:** Entries are keyed by `(language_code, target_word, reading, sense_tag)` rather than `target_word` alone, separating homographs such as `辛い` (*karai* / spicy) and `辛い` (*tsurai* / painful). The same tuple is the stable word-ID hash basis referenced in `pre_implementation_decisions.md` §7.
- **True synonyms:** If two target words are genuinely interchangeable for the same prompt with no clean 1–2 word distinction, do **not** invent a fake hint — either include both in `accepted_answers` or keep only the higher-frequency word in the Ranked pool.

### 3.2 Automated `context_hint` & POS Seeding (`seed_language.py`)
Most words (`umbrella`, `apple`, `sleep`) are unambiguous and keep `context_hint = NULL` to avoid visual clutter. Hints are generated offline in **3 automated passes** (zero runtime cost):

1. **Collision Detection:** After loading the Top 5,000 words (`wordfreq` + `Kaikki.org`), group rows by identical `primary_english_gloss`, identical `target_word` with differing readings (homographs), or identical `reading` with differing meanings (homophones). Only colliding rows (~5–15% of the pool) receive a `context_hint`.
2. **Deterministic Kaikki Extraction (~80% of collisions):**
   - Extract `pos` (`noun`, `verb`, `adj`, `adv`) directly from Kaikki JSONL.
   - Pull domain tags from `senses[].topics` / `senses[].tags` and parenthetical qualifiers inside `glosses` (e.g., `"(of a flavor) spicy"` → `"flavor"`, `"bank (financial institution)"` → `"finance"`).
   - Normalize academic Wiktionary labels (e.g., `"gastronomy"` → `"food"`) via a static lookup table and enforce a strict `<= 2 words / 20 chars` cap.
3. **Offline Local LLM Backfill (~20% of collisions):** For remaining colliding senses lacking structured Kaikki metadata, run a one-time offline batch through the local Ollama model outputting strict Pydantic JSON (`{"context_hint": "speed"}` vs. `{"context_hint": "time"}`).

### 3.3 UI Placement & Schema Impact
A timed sprint card must be scannable in `< 150ms`, so `context_hint` is strictly a 1–2 word micro-pill — never a full sentence:

| Surface / Modality | Display Rule |
| :--- | :--- |
| **Text Mode** | Primary prompt large & centered (e.g., **spicy**). Small muted pills underneath: `[adj]` `taste` *(rendered only when `context_hint` is non-null; add a `3 chars` pill only if synonyms still collide)*. |
| **Image Mode** | **No `context_hint` by default** — the image itself disambiguates. Optional tiny `[pos]` pill only if a noun/verb image is ambiguous. |
| **Audio Mode** | Grades on the **phonetic reading** so homophones (e.g., `はし`) never fail unfairly. No hint during playback; show the full sense (`橋 · はし — bridge`) on the post-answer / skip reveal. |
| **Skip Reveal & Track A Cards** | Full disambiguated form: `辛い（からい）— spicy (taste)`. |

**Schema additions on `vocabulary`:** `pos VARCHAR(16)` and `context_hint VARCHAR(24) NULL`.

---

## 4. Japanese Input Toggle (Romaji IME vs. Direct JIS Kana)

Users select their Japanese input mode before a sprint starts (locked during Ranked runs; persisted via `ja_input_mode` on their profile):

1. **Romaji IME (Default):** Uses `wanakana.toKana(input, { IMEMode: true })`.
   - **Trailing `ん` (`n`) handling:** Auto-match trailing `"n"` when the target ends in `ん` and no longer-valid prefix exists (and document `nn = ん` in the Script Primer).
   - **Katakana ergonomics:** Automatically switch `wanakana` to Katakana (or normalize Katakana ↔ Hiragana during grading) when the target is Katakana, so users never hold `Shift` or toggle `Caps Lock` mid-sprint. Document `-` → `ー` for long vowels.
2. **Direct JIS Kana:** Bypasses `wanakana` and intercepts physical keys via `event.code` using an **ANSI-adapted JIS Kana map**.
   - **ANSI remapping:** Remap the 2 physical JIS-only keys (`ろ` / `IntlRo` and `ー` / `IntlYen`) onto standard ANSI keys (`Backslash` / `Minus`) and render that exact same ANSI layout on the dual-legend virtual keyboard, so what's on screen always matches the user's physical keys.

**Accepted trade-off (from chat discussion, not a separate agreed clause):** scoring Japanese by Kana count equalizes *points per word*, but a JIS Kana touch-typist still physically presses roughly 35–45% fewer keys per word than a Romaji typist for the same points, so expert JIS Kana typists can reach slightly higher top speeds. This was accepted as fine for V1, with input mode shown in the leaderboard **View Details** modal for transparency (see §8.1).

---

## 5. Ranked Scoring, `Accuracy %`, and `Tab`-Skip Penalty

### 5.1 IME-Safe `Typing Accuracy %`
Under auto-advance there is no "wrong submit," and IME intermediates (`k` before `a` → `か`) are not mistakes. Accuracy is measured via **`deleted_units`** — characters removed via Backspace, Delete, or `Ctrl+A` → Delete while typing a word:

```math
\text{Typing Accuracy} = \frac{\text{solved\_units}}{\text{solved\_units} + \text{deleted\_units}}
```

- **Japanese Romaji smoothing:** Deleting a committed Kana counts as `1.0` deleted unit; deleting an uncommitted Latin consonant in the `wanakana` buffer counts as `0.5` deleted units. This keeps Romaji and Direct JIS Kana aligned without making consonant slips free.
- **Skips are tracked separately** from `Typing Accuracy` so players can tell spelling slips from unknown vocabulary.

### 5.2 Proportional `Tab`-Skip Penalty (Two-Layer Defense)
In Ranked sprints, pressing `Tab` triggers:

1. **Mandatory `1.0s` Answer-Reveal Lockout:** Briefly displays the correct answer before advancing (prevents rapid skip-spam and supports Axiom 1).
2. **Proportional Score Deduction (Backend-Enforced):**

```math
\text{skip\_penalty} = \max\big(2,\; \lceil 0.5 \times \text{word.effort\_units} \rceil\big)
```

A flat penalty was rejected in favor of this because it would hit scripts unevenly — a flat deduction is more than a whole 2-Kana word but only half of an 8-Jamo word — and charging the *full* word's `effort_units` would be too brutal for a genuinely unknown word.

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
Rather than comparing learners against an artificial native-speaker dataset (none exists across 10 languages, and a beginner would have 100% of their vocabulary flagged against one), maintain a **separate rolling median** (over the user's last 50 solved words) per `(language_code, modality)`:

```math
\text{ms\_per\_unit} = \frac{\text{reaction\_ms}}{\text{effort\_units}}
```

*(Separating Audio into its own rolling median naturally absorbs clip playback duration without producing negative values when fast users type mid-clip.)*

A word is flagged **`is_struggling = true`** if **any** of the following triggers fire:

- **Skipped** (`Tab`)
- **Heavy backspaces:**
  ```math
  \text{deleted\_units} \ge \max(2,\; \lceil 0.3 \times \text{effort\_units} \rceil)
  ```
- **Slow recall:**
  ```math
  \text{ms\_per\_unit} > 1.5 \times \text{user\_rolling\_median}
  ```
  *(active after a **15-word cold-start** per `(language, modality)`; before 15 words, only Skips and Heavy Backspaces flag)*

**Mode Exclusion:** **Arithmetic Mode is strictly excluded** from vocabulary struggling detection and Track A FSRS — a slow answer to `17 × 6` signals mental-math hesitation, not forgetting the target-language number word. Arithmetic is logged for speed/fluency stats only.

### 6.2 Repetition Rules by Mode

| Mode | Intra-Session Re-Queue (1–2 Batches Later) | Cross-Session FSRS / Future Weighting |
| :--- | :--- | :--- |
| **Ranked** *(Open Dictionary)* | **No (strictly forbidden)** | **No** *(never alters Ranked word selection)* |
| **Unranked Timed** *(Closed / Studied Pool)* | **No** | **Yes** — feeds Track A FSRS + higher future unranked weight |
| **Unranked Timed** *(Open Dictionary)* | **No** | **Opt-in only** — post-sprint 1-click *"Add to Track A Study Deck"* |
| **Endless** *(Closed / Studied Pool)* | **Yes** — re-queue skipped/struggled words 1–2 batches later *after revealing the answer* | **Yes** — checkpoints telemetry every ~15–20 words |
| **Endless** *(Open Dictionary)* | **Optional toggle** *(off by default)* | **Opt-in only** at session end |

Ranked never injects a user's struggled words: otherwise players would not face the same difficulty, and cheaters could "struggle" on 2-letter words on purpose to farm them. A skipped or missed word must always be revealed before it is re-queued — re-asking a word never seen the answer to just tests failure twice.

---

## 7. Rolling Prefetch, Sprint Durations & Endless Mode

- **Rolling Batch Prefetch:** Replaces the fixed 60-word cap (which fast typists exceed). Fetch **30 words** per batch and trigger the next fetch at a flat low-water mark (`remaining <= 15` words). Preload images/audio only for the next **5–8 words** in the queue to conserve mobile data and Cloudflare R2 Class B operations.
- **Ranked Batch Binding:** Every `/next-batch` call in Ranked mode is bound to `(session_id, batch_index)` so players cannot re-roll batches to cherry-pick short words.
- **Durations:** Keep `30s` and `60s` as core timed durations. Add **Endless (Zen / Practice)** as an unranked mode that checkpoints telemetry to the backend every ~15–20 words (and on exit) so tab closes never lose FSRS progress.

---

## 8. Leaderboards & Private Profile / Stats Dashboard

### 8.1 10 Language Leaderboards (Zero Fragmentation)
Separate boards per language × modality × duration × timeframe would create 240–320 boards, most with 0–2 players — killing competitive motivation (the same "empty-room syndrome" that already ruled out live chat).

- **10 Leaderboard Pages total** (1 per Tier-1 language).
- **Official Curated Presets only:** Default tab is **`60s Standard`** (Top 2,000 Open pool, Text + Image), with 2–3 optional preset tabs (e.g., `60s Audio`, `30s Blitz`). Custom configs (char-length filters, Closed Studied pool, `120s`, Arithmetic, Endless) are strictly **Unranked / Personal Best**.
- **Row-Level Transparency:** Clicking any leaderboard row opens a **View Details** modal showing `Net Score`, `Words Solved`, `Typing Accuracy %`, `Skips`, `Sec/Word`, input mode (e.g., Romaji vs. JIS Kana), and date.

### 8.2 Private Profile / Stats Dashboard (Replaces Public "Most Improved")
The public "Most Improved" (7-day `Sec/Word`/delta) tab from `initial Idea.md` (C2) is **cut**: it is trivially gamed by sandbagging (play slow on Monday, normal on Tuesday, claim a huge jump), it punishes steady intermediate progress, and patching it (minimum-run gates, outlier filters) adds scope bloat. Progress tracking instead lives on the user's private Profile / Stats dashboard, per language:

- **7-Day Recall Trend:** Percentage change in `ms_per_unit` and average `Net Score` (last 7 days vs. prior 7 days, gated behind `>= 3` runs so small samples don't look noisy).
- **Personal Bests (PBs):** Best `Net Score`, `Typing Accuracy %`, and `Words Solved` across all Ranked presets and Unranked modes (`120s`, `Arithmetic`, `Endless`).
- **Current Reflex Baseline:** Live rolling median `ms_per_unit` per modality, rolling accuracy, and skip rate.
- **Vocab Recovery (Track A ↔ Track B):** Total studied words, currently `Struggling` count, and **Graduated Words** (previously flagged words now solved cleanly under the `1.5×` threshold).
- **Habit & Volume:** `current_streak`, `longest_streak`, total sprints, and total `effort_units` typed.

**Minimal Schema Additions:** Add `longest_streak` and `ja_input_mode` (`romaji` | `jis_kana`) to `users`/`profiles`, plus an optional lightweight `user_modality_baselines` cache table `(user_id, language_code, modality, rolling_median_ms_per_unit, sample_count, updated_at)` that avoids recomputing the last-50 median on every submission. All other stats compute on read from append-only `sprint_runs` (indexed on `(user_id, language_code, created_at DESC)`) and `user_word_progress`.

---

## 9. Wire Contract & Authoritative Anti-Cheat (Resolves Decisions §1 & §2)

Auto-advance must happen locally — a server round trip per word would add 80–300 ms of lag and destroy the `0ms` feel. Three wire options were weighed in chat:

| Option | How it works | Verdict |
| :--- | :--- | :--- |
| **A. Blocking server-graded stream** | Browser sends each answer and waits for the server | Rejected: 80–300 ms lag between words |
| **B. Non-blocking WebSocket stream** | Local grading plus a background message per word | Rejected for V1: free-tier hosts sleep/drop sockets; highest complexity |
| **C. End-of-sprint event log** | Local grading; one `POST` with the full per-word log at the end | **Chosen:** 0 ms feel, two core calls per sprint, full telemetry kept, extensible to post-V1 keystroke heatmaps without a rewrite |

The server never trusts a client-computed score:

1. **`POST /sprints/start`:** Server creates a `sprint_session` row with `session_id`, `started_at = NOW()` (Postgres server time, not a per-process monotonic clock, so the backend stays stateless across multiple instances), `expires_at = NOW() + duration + 2.5s` (tight network grace window), and issues the first 30-word batch. Subsequent `/next-batch` calls are logged against the same `session_id`.
2. **During Sprint (Client):** Local `0ms` auto-advance (`NFC`-normalized grading); records `[{word_id, typed_answer, reaction_ms, deleted_units, is_skipped}]` plus compact inter-keystroke interval statistics in memory.
3. **`POST /sprints/{session_id}/submit`:** Server validates and recomputes everything before persisting an append-only `sprint_runs` row:
   - **Session & timing integrity:** Session exists, belongs to the authenticated user, has not already been submitted (idempotent; blocks replay attacks), `NOW() <= expires_at`, and `sum(reaction_ms) <= duration + 500ms`.
   - **Answer & batch verification:** Every `word_id` was issued in this `session_id`, and `typed_answer` matches `accepted_answers` (`NFC`-normalized).
   - **Plausibility & cadence checks:** Reject/flag runs exceeding a realistic unit-speed ceiling (e.g., `> 20 effort_units/sec` or median `reaction_ms < 250ms`) or showing robotic, near-zero-variance inter-keystroke intervals — this replaces the old `score × 250ms` rule, which allowed 240 words/min and ignored cadence entirely.
   - **Authoritative calculation:** Server independently computes `Net Score`, `Typing Accuracy %`, `Skips`, and `is_struggling` flags, writes `sprint_runs`, and updates `user_modality_baselines` and Track A FSRS.

**Known, explicitly accepted limitations (not loose ends — discussed and accepted in chat):**
- `accepted_answers` must reach the browser for `0ms` auto-advance, so a script can in principle read them and type at human-like speed; server time cannot detect this. The speed ceiling, cadence check, and server-side batch binding only raise the cost — no browser typing site, including Monkeytype, can be made fully unhackable without destroying UX.
- Per-word `reaction_ms` is client-reported. Faking it only distorts the cheater's own FSRS queue; it cannot raise `Net Score`, which depends on verified solved units, deletions, and skips inside the server-verified window.

---

## 10. Open Questions the Chat Itself Left Unresolved

Everything above was explicitly settled in the chat. The following were raised somewhere in the conversation but never closed out — they are genuine gaps, not fabrications, but they are *not* decisions:

- **Leaderboard timeframes:** whether each preset board keeps the Weekly / All-Time split sketched in the original `initial Idea.md` (C2), or runs All-Time only. The final design (§8.1) never restates this, so it's ambiguous by omission.
- **Mobile input fallback:** `event.code` remapping does not work on soft keyboards, so mobile falls back to the native OS keyboard plus in-app Romaji conversion (discussed at length — see §4). This was discussed as the *practical* answer, but formal developer sign-off was explicitly deferred to `pre_implementation_decisions.md` §10 (Priority 3), which this document does not resolve on its own.
- **Seeded word sequences:** a fixed daily/weekly seeded sequence was floated as a way to let a single Ranked board mix Text + Image + Audio fairly. It was not adopted because the chosen default board (`60s Standard`) is Text + Image only, but it was never formally rejected either — it's simply not needed under the current design.
- **`180s` duration:** present in the original blueprint, explicitly discouraged in discussion (fatigue and high mid-sprint abandonment), and dropped from the durations in §7. Recorded here for history, not because it's still under consideration.
- **Skip lockout accounting in the event log:** the chat settled that `Tab` triggers a `1.0s` reveal lockout (§5.2) and that `sum(reaction_ms) <= duration + 500ms` is checked server-side (§9), but never spelled out whether the lockout second is itself logged as part of a word's `reaction_ms`, folded into dead time between words, or excluded from the sum entirely. This matters for keeping that sum-check mathematically consistent and was not nailed down.

---

## 11. Suggestions (Not Discussed in Chat — Flagged as This Document's Own Extrapolation)

These are reasoned additions from reviewing the above, not anything the chat decided. They should be treated as candidate discussion points, not proposal content, until reviewed on their own:

- **ANSI/JIS key collision check:** the chat concluded `Backslash`/`Minus` work "as long as a standard ANSI-adapted JIS Kana map is used," but a concrete collision check against the rest of the Japanese layout (e.g., does `Minus` already carry a Kana binding for something else in Romaji-adjacent punctuation) was never actually run in chat — only asserted as fine. Running that check before implementation would cheaply close a real risk.
- **Skip-lockout time accounting:** given §10's open item above, one reasonable default would be to exclude the `1.0s` reveal lockout from any word's `reaction_ms` and instead track it as dead-time, then check `sum(reaction_ms) + (skips × 1.0s) <= duration + 500ms`. This is a suggestion, not something stated in the chat.
- **Leaderboard timeframe default:** given the chat's own reasoning for cutting "Most Improved" (sandbagging, scope bloat), an All-Time-only default per preset (with Weekly as a possible later addition rather than a day-one requirement) would be consistent with the same Axiom 4 discipline already applied elsewhere in this document — but this is this document's inference, not a chat decision.

---

## 12. Audit Notes — Where the Pasted Draft Diverged from the Chat

The document pasted into this conversation (also titled "Reflex Arena (Track B) — Design & Scoring Proposal") was compared line-by-line against the actual chat transcript. It is not a wholesale fabrication — the underlying facts, formulas, and numbers are almost all traceable to real turns in the conversation — but it is **not the text the chat actually produced**, and it reorganizes and reframes several points in ways that don't match what was agreed:

1. **New glossary not in the original:** its "Terms used in this document" block (Modality / Closed vs. Open pool / Ranked vs. Unranked vs. Endless) does not appear anywhere in the chat's own §1. It's a reasonable summary of terms used *elsewhere* in the conversation, but presented as if it were part of the original document.
2. **Dropped axiom reference:** its §1 cites only "Axiom 4," while the chat's actual final text cites "Axiom 4 & Axiom 6" together for the scope/stability guardrail.
3. **Relocated content:** the JIS-Kana keystroke trade-off paragraph is moved into §2 (word normalization); in the actual chat it was discussed and written up under the Japanese input toggle section (§4 here).
4. **Reintroduced an already-closed question:** its §4 says the `Backslash`/`Minus` ANSI remapping "must be checked for collisions with existing kana bindings." In the actual chat, when asked directly whether the ANSI keybinding choice would cause issues, the answer given was "No issues... as long as you use a standard ANSI-adapted JIS Kana map" — i.e., it was treated as resolved, not left pending. (Note: §11 of this document independently suggests that check is still worth doing in practice — but that's a new suggestion, not a restatement of something the chat left open.)
5. **Section reordering:** its §8 is "Wire Contract" and §9 is "Leaderboards." The chat's actual final canvas — and the repo's current file — has these in the opposite order (§8 Leaderboards, §9 Wire Contract).
6. **Fabricated §10 "Open Items" section:** no such consolidated section exists in the chat. Several of its individual bullets are grounded in real discussion (the 180s cut, the mobile fallback, seeded sequences), which is why §10 of this document keeps them — but presenting them as an official numbered section of the proposal, as the pasted draft does, is not something the chat itself did.

**Net assessment:** treat the **repo's current `Documentation/Proposal/reflex_arena.md`** as the trustworthy, chat-verified version (sections 1–9 above are effectively that file, reproduced). Treat the **pasted document** as a plausible-sounding but unverified rewrite from a different, undocumented session — useful for the open questions it correctly surfaces (now captured cleanly in §10 above), but not as a source of truth for section numbering, axiom citations, or claims about what was or wasn't "checked."

---

## 13. Appendix: Fixing the GitHub Math Rendering Problem

Two distinct issues were found, both confirmed against GitHub's actual math support (live since May 2022, via MathJax, for `$...$`, `$$...$$`, and fenced `` ```math `` blocks):

1. **Literal currency dollar signs break math parsing.** GitHub treats a bare `$` as a potential math delimiter. Text like "`$0-tier infrastructure`" or "`$0/month`" elsewhere in the document can pair up with the next stray `$` and silently turn a stretch of ordinary prose into a broken math span, which can also disrupt rendering of nearby legitimate formulas. **Fix applied in this document:** currency `$0` references are written as "zero-dollar" in prose instead of "`$0`", avoiding the delimiter risk entirely. If a literal `$` must appear in prose elsewhere in the repo's other docs (`tech_stack.md`, `architecture.md`), escape it as `\$`.
2. **A one-time string-escaping corruption (seen earlier in the same chat, now fixed in the repo copy).** When the original proposal was generated, the LaTeX was embedded inside a non-raw Python triple-quoted string. Python interpreted `\t`, `\f`, etc. as real tab/form-feed control characters before the text ever reached GitHub, corrupting `\text`, `\frac`, `\big`, `\rightarrow`, and `\times` into unreadable control bytes. This was caught and fixed mid-chat by regenerating the file. All formulas in this document use `` ```math `` fenced blocks (GitHub's most robust math syntax, since fenced-code parsing isn't confused by stray `$` elsewhere in the file) and were written directly, not round-tripped through an unescaped string, so this failure mode does not apply here.
