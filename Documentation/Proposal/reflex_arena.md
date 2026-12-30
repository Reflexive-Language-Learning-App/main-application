# Reflex Arena (Track B) — Design & Scoring Proposal

> **Status** · [Stage 4.5 passed locally](../Implementation/arena-acceptance.md#stage-45). [Deployment](../Implementation/arena-deployment.md) is current. Hosted Neon and cross-site acceptance are required before Stage 5.
> **Location:** `Documentation/Proposal/reflex_arena.md`
> **Related Docs:** [`project_axioms.md`](../Foundational/project_axioms.md), [`tech_stack.md`](../Foundational/tech_stack.md), [`pre_implementation_decisions.md`](pre_implementation_decisions.md), [`track-a-v1/`](track-a-v1/README.md) (Track A), [`../Foundational/design-notes.md`](../Foundational/design-notes.md) (Identity & Auth decisions)
> **Labels used below:** **[V1]** ships in the first release (Stages 1–5) · **[Later]** designed but deliberately not in V1 · **[Cut]** rejected. Decision status for every question lives in [§14](#14-decision-register).

---

---

## 1. Purpose, Guardrails & V1 Scope

Track B (**Reflex Arena**) is the timed active-recall sprint engine that builds automaticity across the 10 Tier-1 languages. A prompt appears, the player types the target-language word, the next word appears instantly. Two constraints govern every decision:

1. **Genuine Learning Utility (Axiom 1):** mechanics reinforce real recall — no skip-farming, no ambiguous guessing, and typing the foreign language the way it is really typed is itself part of the product.
2. **Scope Discipline & Free-Tier Stability (Axiom 4 & Axiom 6):** a `0ms` local auto-advance feel, with lightweight, stateless HTTP verification on zero-dollar infrastructure (Render + Neon PostgreSQL).

The build is **template-first, one language at a time**: a language-agnostic engine (layout data + input engine + grading + scoring) is proven end to end on **Spanish**, then on **Japanese** (the hardest stateful case), and only then are the other languages added as data files.

### 1.1 V1 at a glance

| Area | **[V1]** | **[Later]** |
|---|---|---|
| Language | Spanish (`es`, one pool; regional variants via `accepted_answers`) | Japanese (Stage 6), then Korean, Hindi, Tamil, Arabic, Russian, French, German, Portuguese as data (Stage 12) |
| Word pool | Open dictionary — Top 2,000 content-word lemmas | Closed / Studied pool once Track A exists |
| Prompt | English gloss + `[pos]` / `context_hint` pills; English is assumed to be the learner's language | Other base languages, `native_language`, target-language synonym clue |
| Modality | Text → type target word | Image (Stage 8), Audio (Stage 9) |
| Modes | Unranked Timed 30s / 60s (client-only Stage 2, server-verified Stage 4); Ranked `60s Standard` (Stage 4 sessions, Stage 5 board) | Zen + Gauntlet (Stage 10), custom Unranked incl. length filter and `120s` (Stage 11) |
| Input | Physical keyboard through the `event.code` key-mapper, with Spanish dead-key accents and the glowing dual-legend on-screen keyboard | Japanese Romaji / JIS Kana (Stage 6), OS soft-keyboard path (Stage 7), in-app touch keyboard (last) |
| Accounts | Stages 1–2 need no backend; server-verified runs need a signed-in user (Identity email/password has shipped) | Guest play depends on Identity guest mode (post-V1, §14 #34) |
| Anti-cheat | Server recompute, issued-word check, two-sided time window, one-submit, generous speed ceiling | Rate limits, flag/review tooling, heartbeat, answer hashing |
| Not in V1 | Struggling-word detection, `user_modality_baselines`, FSRS write-back, private Profile dashboard, Arithmetic, checkpoints, Script Drill | — |

---

---

## 2. Word Normalization: `grapheme_count` vs. `effort_units`

JavaScript's `.length` (UTF-16 code units) and Python's `len()` (code points) behave inconsistently across scripts. To separate visual display from physical typing work, `seed_language.py` pre-computes **two distinct integer columns** on every `vocabulary` row:

| Metric | Computation (Seed Time) | Used For |
| :--- | :--- | :--- |
| **`grapheme_count`** | Visual grapheme clusters (`regex \X` in Python; `Intl.Segmenter` in browser) | UI hints, blank-space rendering, and user-facing character-length filters (`2–4 chars`). |
| **`effort_units`** | Canonical typing effort per script family (excluding `Shift` modifiers) | Batch balancing, and `ms_per_unit` speed normalization. |

### `effort_units` Rules by Script Family

| Script Family | `effort_units` Definition | Example | `grapheme_count` | `effort_units` |
| :--- | :--- | :--- | :---: | :---: |
| **Latin** (Spanish **[V1]**) | `NFC` grapheme count, **plus 1 for every dead-key accent keystroke**: a plain letter and `ñ` cost 1, an accented vowel (`á é í ó ú`) or `ü` costs 2 (§10.2) | `café` / `año` / `pingüino` | `4` / `3` / `8` | `5` / `3` / `9` |
| **Cyrillic / Arabic** **[Later]** | Grapheme count (`NFC`-normalized) | `كتاب` | `4` | `4` |
| **Hindi / Tamil** **[Later]** | Unicode code point count (`len(nfc_word)`) — base + matras + virama/pulli | `தமிழ்` / `नमस्ते` | `3` / `3` | `5` / `6` |
| **Korean** **[Later]** | Decomposed Hangul Jamo count (`NFD` Jamo) | `한국어` / `바나나` | `3` / `3` | `8` / `6` |
| **Japanese** **[Later]** | Canonical Kana count (Hiragana/Katakana) | `かさ` / `がっこう` | `2` / `4` | `2` / `4` |

Because leaderboards are strictly per-language, `effort_units` only needs to be fair *within* each language — Tamil points need not equal Spanish points. Scoring Japanese by Kana count ensures Romaji IME and Direct JIS Kana players earn identical points for the same word.

### 2.1 Units follow what was typed **[V1]**
A prompt can accept several answers (`car` → `coche`, `carro`, `auto`). Points follow **the accepted variant the player actually typed**: `effortUnits(typed_answer, language)` is computed live on the client and recomputed on the server with the same rules. The stored `vocabulary.effort_units` (the canonical answer) is used for batch balancing and the later length filter. Ranked skips use the minimum effort across accepted answers. Scoring by the canonical word would hand free points to shorter variants; scoring by the shortest variant would punish players who know the other regional word.

### 2.2 Client/server parity **[V1]**
The TypeScript and Python implementations of `effortUnits` must agree exactly. One shared JSON file of `typed string → units` vectors is the single test source for both suites.

---

---

## 3. Context Disambiguation & `context_hint` Pipeline

### 3.1 Preventing Ambiguous Prompts (Axiom 1)
- **Complete lexical words only:** the vocabulary sprint never prompts an isolated bare Kanji (single-character *Kanji* study belongs to Track A). A bare `生` carries over a dozen context-dependent meanings and readings. **Alphabets and syllabaries are a different case** — each character has one canonical sound — and may get their own Unranked Script Drill (§11.4).
- **Sense-keyed vocabulary identity:** entries are keyed by `(language_code, target_word, reading, sense_tag)` rather than `target_word` alone, separating homographs such as `辛い` (*karai* / spicy) and `辛い` (*tsurai* / painful). Rows are one per `(lemma, part of speech)` with the primary sense, so `sense_tag = "{pos}.{n}"` (for example `verb.1`); `reading` is empty for Spanish. The same tuple is the stable word-ID hash basis referenced in `pre_implementation_decisions.md` §7 (§14 #21).
- **True synonyms:** If two target words are genuinely interchangeable for the same prompt with no clean 1–2 word distinction, do **not** invent a fake hint — either include both in `accepted_answers` or keep only the higher-frequency word in the Ranked pool. Points then follow §2.1.
- **V1 pool construction (§14 #48):** a **lemma** is the dictionary headword that stands for a family of inflected forms (`tengo`, `tienes`, `tuvo` → `tener`; `casas` → `casa`; `buenas` → `bueno`). The Spanish Top 2,000 is built as: take the frozen `wordfreq` ranking → map each surface form to its lemma through Kaikki's form-of links → sum frequencies per lemma → keep only **nouns, infinitive verbs, adjectives and adverbs** (no function words such as `de` / `que` / `se`, proper nouns, or multi-word entries) → rank → take the first 2,000, one row per `(lemma, part of speech)` with its primary sense and gloss.
  - **Ambiguous forms.** Omit frequency when Kaikki also identifies a function-word reading. Divide the remaining ambiguous mass equally among eligible heads, for example `fue` between `ser` and `ir`. Review dominant inflections and sense choices. The rankings are estimates.
  - **Hard cases:** plural-only nouns (`vacaciones`) are lemmas as written; gendered pairs (`niño` / `niña`) depend on the dictionary; derived words (`rápido` / `rápidamente`, diminutives) are separate lemmas; participles can be verb forms or their own adjective entry.
  - **Cost:** players learn infinitives, not conjugations — conjugation practice would be a future mode.

### 3.2 Automated `context_hint` & POS Seeding (`seed_language.py`)
Use short hints only where they help distinguish meanings. The Spanish pilot uses two deterministic passes followed by manual corrections.

1. **Collision detection.** Group the 2,000 selected entries by English gloss. Check for indistinguishable prompts after considering part of speech and hints. Require matching accepted answer sets or resolve the collision before import.
2. **Deterministic Kaikki Extraction:**
   - Extract `pos` (`noun`, `verb`, `adj`, `adv`) directly from Kaikki JSONL.
   - Pull domain tags from `senses[].topics` / `senses[].tags` and parenthetical qualifiers inside `glosses` (e.g., `"(of a flavor) spicy"` → `"flavor"`, `"bank (financial institution)"` → `"finance"`).
   - Normalize academic Wiktionary labels (e.g., `"gastronomy"` → `"food"`) via a static lookup table and enforce a strict `<= 2 words / 20 chars` cap.
3. **Later only — Offline Local LLM Backfill (~20% of collisions):** For remaining colliding senses lacking structured Kaikki metadata, run a one-time offline batch through the local Ollama model outputting strict Pydantic JSON (`{"context_hint": "speed"}` vs. `{"context_hint": "time"}`).

### 3.3 UI Placement & Schema Impact
A timed sprint card must be scannable in `< 150ms`, so `context_hint` is strictly a 1–2 word micro-pill — never a full sentence:

| Surface / Modality | Display Rule | Status |
| :--- | :--- | :---: |
| **Text Mode** | Primary prompt large & centered (e.g., **spicy**). Small muted pills underneath: `[adj]` `taste` *(rendered only when `context_hint` is non-null; add a `3 chars` pill only if synonyms still collide)*. | **[V1]** |
| **Image Mode** | **No `context_hint` by default** — the image itself disambiguates. Optional tiny `[pos]` pill only if a noun/verb image is ambiguous. | **[Later]** |
| **Audio Mode** | Grades on the **phonetic reading** so homophones (e.g., `はし`) never fail unfairly. No hint during playback; show the full sense (`橋 · はし — bridge`) on the post-answer / skip reveal. | **[Later]** |
| **Word review** | Show the full answer, cue, part of speech and hint. Include an active prompt at timeout without a skip penalty. | **[V1]** (review screen) |

**Schema additions on `vocabulary`:** `pos VARCHAR(16)` and `context_hint VARCHAR(24) NULL`.

---

---

## 4. Japanese Input Toggle (Romaji IME vs. Direct JIS Kana) **[Later — Stage 6]**

Users select their Japanese input mode before a sprint starts (locked during Ranked runs; persisted via `ja_input_mode` on their profile):

1. **Romaji IME (Default):** Uses `wanakana.toKana(input, { IMEMode: true })`.
   - **Trailing `ん` (`n`) handling:** Auto-match trailing `"n"` when the target ends in `ん` and no longer-valid prefix exists (and document `nn = ん` in the Script Primer).
   - **Katakana ergonomics:** Automatically switch `wanakana` to Katakana (or normalize Katakana ↔ Hiragana during grading) when the target is Katakana, so users never hold `Shift` or toggle `Caps Lock` mid-sprint. Document `-` → `ー` for long vowels.
2. **Direct JIS Kana:** Bypasses `wanakana` and intercepts physical keys via `event.code` using an **ANSI-adapted JIS Kana map**.
   - **ANSI remapping:** Remap the 2 physical JIS-only keys (`ろ` / `IntlRo` and `ー` / `IntlYen`) onto standard ANSI keys (`Backslash` / `Minus`) and render that exact same ANSI layout on the dual-legend virtual keyboard, so what's on screen always matches the user's physical keys.

**Accepted trade-off:** scoring Japanese by Kana count equalizes *points per word*, but a JIS Kana touch-typist still physically presses roughly 35–45% fewer keys per word than a Romaji typist for the same points, so expert JIS Kana typists can reach slightly higher top speeds. Accepted for V1, with input mode shown in the leaderboard **View Details** modal (§9.1).

**Open for Stage 6:** whether Japanese answers are kana-only (kanji cannot be typed through `wanakana`), and a concrete collision check of the `Backslash` / `Minus` remap against the rest of the Kana layout (§14 #15, #18).

---

---

## 5. Ranked Scoring, `Accuracy %`, and `Tab`-Skip Penalty

### 5.1 IME-Safe `Typing Accuracy %` **[V1]**
Under auto-advance there is no "wrong submit," and IME intermediates (`k` before `a` → `か`) are not mistakes. Accuracy is measured via **`deleted_units`** — units removed via Backspace while typing a word:

```math
\text{Typing Accuracy} = \frac{\text{solved\_units}}{\text{solved\_units} + \text{deleted\_units}}
```

- **Only words that end solved count.** Exclude deletions on skipped or unfinished words. When the denominator is zero, the stored convention is 1 and the interface displays **—**. An unfinished word stays in the local review and never enters the submission.
- **Deleting a character removes the units it earned:** a plain letter or `ñ` is 1 unit; an accented vowel or `ü` is 2 (§10.2). A stray or cancelled dead-key accent is 1 deleted unit.
- **Japanese Romaji smoothing [Later]:** Deleting a committed Kana counts as `1.0` deleted unit; deleting an uncommitted Latin consonant in the `wanakana` buffer counts as `0.5` deleted units.
- **Skips are tracked separately** from `Typing Accuracy` so players can tell spelling slips from unknown vocabulary.
- **Avg. Solve Time** is the mean prompt-to-correct-answer interval for solved words, in seconds. Show **—** if no reliable average exists. This feedback does not affect score, skip cost or the server speed metric.

### 5.2 Proportional `Tab`-Skip Penalty **[V1]**
In Ranked, pressing Tab skips the current word and applies a backend-enforced deduction. Unranked skips cost zero.

```math
\text{skip\_penalty} = \max\big(2,\; \lceil 0.5 \times \text{minimum accepted effort} \rceil\big)
```

Compute the minimum over the frozen accepted answers with the same accent-aware effort function as for solved words. A prompt accepting both `hallar` and `encontrar` always costs 3 on a Ranked skip. A correct answer still earns 6 or 9 units respectively. Ignore partial input and deletions on skips.

- **Review after the sprint.** Needs Review combines skipped prompts with any final unfinished prompt. Only explicit Ranked skips incur a penalty. Solved shows the spelling entered and All Words keeps encounter order. Review preserves the cue, part of speech, hint and alternatives.
- **Accidental double-skip guard:** held-key repeats (`event.repeat`) are ignored and a **250 ms** cooldown follows each skip (tunable constant).
- In Unranked / Zen modes a skip carries no deduction.

### 5.3 Primary Ranked `Net Score` & Tie-Breaker Chain **[V1]**

```math
\text{Net Score} = \max\Big(0,\; \text{round}\big((\text{solved\_units} \times \text{Typing Accuracy}) - \sum \text{skip\_penalties}\big)\Big)
```

This is simply "units solved, scaled by accuracy, minus skip penalties" (it algebraically equals `solved² ÷ (solved + deleted)` before penalties — nothing more exotic than that). If two runs tie on `Net Score`, break ties in order:

1. Higher `Typing Accuracy %`
2. Fewer `Skips`
3. Higher `Words Solved`
4. Earlier `created_at` timestamp

### 5.4 The unfinished last word

When time expires, the active word appears in Needs Review with its accepted answers and a no-penalty label, even if the player typed nothing. The client submits no event for it. It contributes no points, skip, deletion cost or solve time. If the queue is empty, there is no final prompt to reveal. Partial credit remains a future proposal requiring server verification.

---

---

## 6. Struggling-Word Detection & Mode Repetition Rules **[Later — needs Track A]**

Future struggling-word detection could use per-word timing, deletions and skips independently of `Net Score`. Arena currently records graded results (§8). It does not update Track A schedules.

### 6.1 Personal Rolling Baseline Formula
Rather than comparing learners against an artificial native-speaker dataset (none exists across 10 languages, and a beginner would have 100% of their vocabulary flagged against one), maintain a **separate rolling median** (over the user's last 50 solved words) per `(language_code, modality)`:

```math
\text{ms\_per\_unit} = \frac{\text{reaction\_ms}}{\text{effort\_units}}
```

*(Separating Audio into its own rolling median naturally absorbs clip playback duration without producing negative values when fast users type mid-clip. If input method is also baselined, an OS-keyboard run must not shift a physical-keyboard baseline — §14 #29.)*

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

**Mode Exclusion:** **Arithmetic Mode is strictly excluded** from vocabulary struggling detection and Track A FSRS — a slow answer to `17 × 6` signals mental-math hesitation, not forgetting the target-language number word.

### 6.2 Repetition Rules by Mode

| Mode | Intra-Session Re-Queue (1–2 Batches Later) | Cross-Session FSRS / Future Weighting |
| :--- | :--- | :--- |
| **Ranked** *(Open Dictionary)* | **No (strictly forbidden)** | **No** *(never alters Ranked word selection)* |
| **Unranked Timed** *(Closed / Studied Pool)* | **No** | **Yes** — feeds Track A FSRS + higher future unranked weight |
| **Unranked Timed** *(Open Dictionary)* | **No** | Deferred. No Study Deck action or automatic learning writes. |
| **Zen** *(Closed / Studied Pool)* | **Yes** — re-queue skipped/struggled words 1–2 batches later *after revealing the answer* | **Yes** — on session end |
| **Zen** *(Open Dictionary)* | **Optional toggle** *(off by default)* | **Opt-in only** at session end |

Ranked never injects a user's struggled words: otherwise players would not face the same difficulty, and cheaters could "struggle" on 2-letter words on purpose to farm them. A skipped or missed word must always be revealed before it is re-queued — re-asking a word never seen the answer to just tests failure twice.

---

---

## 7. Batches, Durations & the Endless Family

### 7.1 Rolling prefetch **[V1]**
Fetch **30 words** per batch and trigger the next fetch at a flat low-water mark (`remaining <= 15`). Later modalities preload images/audio only for the next **5–8 words** to conserve mobile data and Cloudflare R2 Class B operations. A word never repeats within a session (later batches exclude already-issued words). Words issued but never reached are ignored at submit — no penalty.

### 7.2 Balanced batches (§14 #20) **[V1 — Stage 3]**
Batch difficulty varies with word length (a batch of 2-unit words yields far more words in 60s than a batch of 8-unit words), so unconstrained random batches add luck and invite re-rolling. Batches are therefore **stratified**:

1. Split the pool into **3 effort bins** with edges at the pool's quantiles (edges stored with the pool version).
2. Each batch takes a fixed quota from each bin, **proportional to the pool**, using randomized rounding so the expected share is exact and the batch always has 30 words.
3. Within a bin, sample **uniformly without replacement**. Exclude already issued IDs and normalised canonical spellings. V2 also excludes equivalent tasks (normalised cue, POS and hint) across batches and redraws within-batch collisions. Keep sense UUIDs distinct.

With quotas matching the pool's proportions every word has the same chance as any other, so no word is systematically over- or under-used, and batch totals stay in a narrow band. **Acceptance test:** over 100,000 simulated batches on the real Spanish pool, each word's frequency is within ±10% of expected and 95% of batch totals are within ±10% of the mean total.

### 7.3 Ranked batch binding & abandoned sessions **[V1]**
Every `/next-batch` call is bound to `(session_id, batch_index)`, so a session can never re-roll a batch, and a user has one open session at a time (§8). Balanced batches remove the incentive to cherry-pick a first batch, so V1 **logs** abandoned sessions (derived, per user) without limiting them. A later limit — starting point 10 abandoned starts in 10 minutes → a 5-minute cooldown on `/start`, per account, tuned from the logs — needs Identity's queued rate limiting or a small Arena counter.

### 7.4 Durations
**[V1]** `30s` and `60s`. **[Later]** `120s` as a custom Unranked option. **[Cut]** `180s` (fatigue, high abandonment).

### 7.5 Endless family **[Later — Stage 10]**
The no-timer "Endless" idea splits in two. There are **no checkpoints in V1**: their only purpose was protecting FSRS progress, which V1 does not write.

- **Zen:** no timer, client-only, no persistence — a practice mode.
- **Gauntlet:** round-based and escalating. A round is `n` words in `T` seconds with mean effort `e`; its required speed is `n × e ÷ T` units/sec. Each cleared round raises that speed by a few percent, rotating three levers — more words, less time, longer words (by shifting the bin quotas of §7.2) — until it reaches a ceiling calibrated from real Ranked data. A round is just a balanced batch with a time limit, and "highest round reached" could become a fair board because the requirement at round `r` is the same for everyone. **Open (§14 #46):** whether a failed round ends the run or costs a life, whether skipping is allowed, whether it is rankable, and whether to verify with a single final submit or per-round issuance.

---

---

## 8. Wire Contract & Layered Anti-Cheat (Resolves Decisions 1 & 2)

Auto-advance must happen locally — a server round trip per word would add 80–300 ms of lag and destroy the `0ms` feel. Three wire options were weighed:

| Option | How it works | Verdict |
| :--- | :--- | :--- |
| **A. Blocking server-graded stream** | Browser sends each answer and waits for the server | Rejected: 80–300 ms lag between words |
| **B. Non-blocking WebSocket stream** | Local grading plus a background message per word | Rejected for V1: free-tier hosts sleep/drop sockets; highest complexity |
| **C. End-of-sprint event log** | Local grading; one `POST` with the full per-word log at the end | **Chosen [V1]:** 0 ms feel, few core calls per sprint, full telemetry kept |

The server never trusts a client-computed score. Flow **[V1 — Stage 4]**, in four steps:

1. **`POST /sprints/start`** (signed-in; Ranked also needs a verified email, §9.1): creates a `sprint_sessions` row and issues the first 30-word batch, recording each issued `word_id` with its batch index. **No clock starts yet.** A user has **one open session**: a new `/start` marks the previous unfinished one abandoned, which stops scouting several first batches in parallel without needing a rate limiter.
2. **`POST /sprints/{session_id}/begin`.** The client preloads and runs the 3-2-1 countdown, then calls `/begin` (idempotent; must arrive within 10 minutes of `/start`). The server sets `begin_at = NOW()` (Postgres time, so the backend stays stateless across instances) and the client starts its clock when the call is acknowledged — a one-time ~100–300 ms before the clock, never inside it.
3. **Play.** Everything is local: `0ms` auto-advance, a timestamp-based timer (so background throttling cannot drift it), and the client keeps `[{word_id, typed_answer, reaction_ms, deleted_units, is_skipped}]`. At `remaining <= 15` it calls **`POST /sprints/{session_id}/next-batch`**: batch indexes are sequential, only valid after `/begin`, and capped at 10 per session.
4. **`POST /sprints/{session_id}/submit`** — the submit handler validates (§8.1), recomputes the score and writes an append-only `sprint_runs` row (§8.2). **[Later]** When the mode and pool qualify under §6.2 it also hands the per-word results to Track A through `Immersion`'s public functions; Ranked and Arithmetic never do, and V1 writes nothing to Track A (§15).

Errors use the repo's existing `{detail: "CODE"}` shape (Identity has not yet decided whether to standardise it).

### 8.1 What the server checks
Structure is rejected; answers are scored.

| Check | Outcome | Plain meaning |
| :--- | :--- | :--- |
| **Owner** | reject | The session belongs to the logged-in user. |
| **Replay / one submit** | returns the original result | A session is submitted once; a second submit (retry, or a re-sent captured request) never saves again. |
| **Time window** | reject | The submit arrives inside the two-sided window below. |
| **Issued words** | reject | Every logged `word_id` was issued to this session, from any batch. |
| **Time budget** | reject | `sum(reaction_ms) <= duration + 500ms`. |
| **Speed ceiling** | logged; **enforced from Stage 5** | `units_per_sec` is stored for every run (below). |
| **Answers** | **score, don't reject** | A word logged as solved whose `typed_answer` matches no accepted answer is scored as unsolved and the mismatch is logged. |

```math
\text{begin\_at} + \text{duration} - 2\text{s} \;\le\; \text{submit\_time} \;\le\; \text{begin\_at} + \text{duration} + 60\text{s}
```

The **lower bound is the valuable half**: a script can fabricate a perfect 60-second log in milliseconds, but it cannot make the server's clock run faster, so every forged run costs a real 60 seconds. The generous upper bound exists for retries (§8.3).

**Speed ceiling.** Forging a result needs nothing more than an edited request, so enforcement matters the moment scores are public — not before. Stage 4 only stores `units_per_sec`; before the Stage 5 leaderboard opens, a per-script value is set from observed honest runs, with headroom (starting guess: 25 units/sec), and the enforcement flag is switched on.

**Why answers are scored, not rejected.** Rejecting the whole run would erase an honest player's sprint over a grading bug, while a faker gains nothing from a mismatch. Worked example — 40 words touched at 6 units each, 38 solved, 2 skipped, 12 deleted units, skip penalty `max(2, ceil(0.5×6)) = 3`:

| Case | Reject-the-run | Score mismatches as unsolved |
| :--- | :--- | :--- |
| No mismatch | Net `round(228 × 0.95 − 6)` = **211** | **211** |
| One honest word mismatches (a client/server accent disagreement) | Run lost | 37 solved = 222 units; that word's deletion drops out (11 deleted); Net `round(222 × 0.953 − 6)` = **206**, saved and logged |
| A faker claims 100 garbage words | Rejected | All unsolved → **0**, logged |
| Unissued word, blown time budget, wrong owner | Rejected | **Rejected** — structural violations always are |

Client and server grading agree 100% for honest play, so any logged mismatch points at a real bug.

### 8.2 Stored data
- **`sprint_sessions`:** `session_id`, `user_id`, `language_code`, `mode`, `pool_version`, `duration_s`, issued batches (`batch_index` → `word_id`s), `started_at`, `begin_at`, status (`issued` → `begun` → `submitted`). **Abandoned** is derived on read — a session never submitted after its window closed (or 10 minutes after `/start` if never begun) — so there is no separate table and V1 can count abandoned sessions per user without limiting them.
- **`sprint_runs`** (append-only): `session_id` (unique), `user_id`, `language_code`, `mode`, `pool_version`, `duration_s`, `net_score`, `solved_units`, `deleted_units`, `accuracy`, `skips`, `words_solved`, `units_per_sec`, `input_method`, `mismatches`, **`word_log` (JSONB — one entry per word touched)**, `created_at`; indexed for the leaderboard and for per-user history. Storing the per-word log now means struggling detection and "Graduated Words" can be computed retroactively when Track A exists (§15).
- **Rounding:** `Net Score` rounds **half up** in both TypeScript and Python (Python's built-in `round` rounds half to even, so the two would silently disagree).
- **Modes in Stage 4:** `unranked_timed` and `ranked`. Ranked uses the frozen pool but has no board until Stage 5; its email gate (`current_active_user` plus `is_verified`) is checked at `/start`, so a player never plays a sprint that cannot count.

### 8.3 Client failure handling and retry states **[V1]**
There is no local fallback sprint: it would be a second code path producing unverified runs that look real. Cold starts are handled by pre-warming (§14 #5); a request can still fail on a redeploy or a dropped connection, so each call has a defined state. Retries back off at 1, 2, 4, then 8 s, about 5 attempts (~30 s).

| Call | What the user sees |
| :--- | :--- |
| `/start` | "Connecting to the server…" with a disabled Start → "Still trying… (attempt n)" → on exhaustion a clear message with **Try again** / **Back to lobby**. Retrying is safe: one open session per user means a repeated `/start` simply replaces the earlier one. |
| `/begin` | Call after countdown. Retry before play, aligning the timer to the original server start on acknowledgement. |
| `/next-batch` | Silent background retry; the 15-word buffer is the margin (about 20–30 s of typing). Only if the buffer runs dry, a small "Reconnecting…" over the prompt card — the clock keeps running. |
| `/submit` | "Time's up! Saving your result… Retrying (2/5) — pending recovery is time limited." The payload is held in memory and `localStorage`. On a rejected session (logged out elsewhere, sessions revoked) the client prompts a re-login and resubmits — the session row is tied to the user id, not to a cookie. |

Credentials and transport (cookie by default, Bearer fallback) are handled entirely by the existing API client; the Arena never touches them.

### 8.4 Hidden tab **[V1]**
In Ranked and Unranked Timed, if the page is hidden for more than **1.5 s in total** (`visibilitychange`), the run is voided with a message; Zen pauses instead **[Later]**. `visibilitychange` fires on tab switch, minimise, app switch and screen-off. A window merely visible beside the sprint is not detected — accepted (§13). Window `blur` is deliberately not used to void a run (it fires on harmless clicks); it only drives the cosmetic focus overlay. The client reports hidden time, so this is a UX guard, not a security control.

### 8.5 Dependencies
- **Identity & Auth** (shipped; decisions in [`../Foundational/design-notes.md`](../Foundational/design-notes.md#identity--auth-v1-emailpassword-sessions-verification-reset-account-lifecycle)): `GET /users/me`, `current_verified_user`, and a cookie-by-default / Bearer-fallback transport that handles Safari. Identity exposes verified `current_user` and active-only `current_active_user` from `profiles.py` (§14 #43). Rate limiting, guest mode and GitHub OAuth are still queued in [`../Implementation/out-of-scope-for-v1/`](../Implementation/out-of-scope-for-v1/README.md). Verification and reset emails are sent over SMTP (Gmail with an App Password by default), so the Ranked email gate works for real users.
- **Neon.** Follow the [deployment checklist](../Implementation/arena-deployment.md#deployment-checklist). Coordinate shared settings with Identity and Track A. Keep public scores disabled until hosted verification and Stage 5 safeguards are complete.

---

## 9. Leaderboards & Private Profile / Stats Dashboard

### 9.1 10 Language Leaderboards (Zero Fragmentation)
Separate boards per language × modality × duration × timeframe would create 240–320 boards, most with 0–2 players — killing competitive motivation (the same "empty-room syndrome" that already ruled out live chat).

- **10 Leaderboard Pages total** (1 per Tier-1 language). **[V1]:** the Spanish page, one preset.
- **Official Curated Presets only:** Default tab is **`60s Standard`** (Top 2,000 Open pool). In V1 it is **Text-only**; it becomes Text + Image at Stage 8. Optional preset tabs (`60s Audio`, `30s Blitz`) are **[Later]**. Custom configs (char-length filters, Closed Studied pool, `120s`, Arithmetic, Zen/Gauntlet) are strictly **Unranked / Personal Best**.
- **One row per user:** the user's best Ranked run for that preset, ordered by §5.3.
- **Input-method filter [V1 UI; second value arrives with Stage 7]:** every run stores its observed `input_method` (§10.5). The board has a filter (All / Keyboard / OS keyboard) rather than separate boards. The default view follows the user's most recent run's observed method; a first-time visitor gets a device guess (touch-only with no fine pointer → OS keyboard, otherwise physical). A visible chip always states the active filter, and the user's own row stays reachable.
- **Eligibility:** signed-in users only. The **soft email-verification gate** uses the active user’s `is_verified` flag at Ranked `/start` (§8.2). Verification emails are sent over SMTP (Identity design notes), so the gate works for real users; a production mail provider is a later Identity decision.
- **Proposed row details.** Show net score, words solved, typing accuracy, skips, input method and date. Decide leaderboard timing metrics separately. The current local average is not a ranking rule.
- **Timeframes:** open — Weekly / All-Time split vs. All-Time only (suggested: All-Time only, with Weekly added later) (§14 #27).

### 9.2 Private Profile / Stats Dashboard **[Later]** (Replaces Public "Most Improved")
The public "Most Improved" (7-day `Sec/Word`/delta) tab from `initial Idea.md` (C2) is **cut**: it is trivially gamed by sandbagging (play slow on Monday, normal on Tuesday, claim a huge jump), it punishes steady intermediate progress, and patching it adds scope bloat. Progress tracking lives on the user's private Profile / Stats dashboard, per language:

- **7-Day Recall Trend:** change in `ms_per_unit` and average `Net Score` (last 7 days vs. prior 7 days, gated behind `>= 3` runs).
- **Personal Bests (PBs):** best `Net Score`, `Typing Accuracy %`, and `Words Solved` across Ranked presets and Unranked modes (keyed per config for custom configs).
- **Current Reflex Baseline:** live rolling median `ms_per_unit` per modality, rolling accuracy, and skip rate.
- **Vocab Recovery (Track A ↔ Track B):** studied words, currently `Struggling` count, and **Graduated Words**.
- **Habit & Volume:** `current_streak`, `longest_streak`, total sprints, and total `effort_units` typed.

**Minimal schema additions (when built):** `longest_streak` and `ja_input_mode` on the profile, an optional `user_modality_baselines` cache `(user_id, language_code, modality, rolling_median_ms_per_unit, sample_count, updated_at)`, and statistics computed on read from append-only `sprint_runs` (indexed on `(user_id, language_code, created_at DESC)`). A public display name does not exist yet — the Identity `users` table holds only an email — so the leaderboard needs a profile field first (§14 #35).

---

---

## 10. Input Methods & Keyboard

### 10.1 Key-mapper principle **[V1]**
The engine reads **which physical key** was pressed (`KeyboardEvent.code`), not the character the OS printed, and looks the key up in a per-language layout table. Codes describe physical position and do not vary with the user's locale, which is what lets any script be typed without switching OS input methods. MDN lists `code` as not Baseline, and virtual keyboards only get a best-effort value, so Stage 1 includes a manual browser check (see the ladder).

### 10.2 Spanish layout **[V1]**
The layout is data. Positions follow a real Spanish keyboard and the US-International layout, so the skill transfers to real typing:

| Physical key (`code`) | Produces | Notes |
| :--- | :--- | :--- |
| `KeyA`–`KeyZ` | `a`–`z` | QWERTY positions |
| `Semicolon` | `ñ` | The key labelled Ñ on Spanish hardware reports `Semicolon`; 1 unit |
| `Quote` | acute dead key | Then `a e i o u` → `á é í ó ú`; 2 units |
| `Shift` + `Quote` | diaeresis dead key | Then `u` → `ü`; 2 units |
| `IntlBackslash`, digits, other punctuation | ignored | No-op, not counted as deletions |

Dead-key rules: an accent followed by a non-matching key is dropped, the key is processed normally, and the stray accent is 1 deleted unit; a repeated accent key or `Backspace` cancels a pending accent (1 deleted unit). Output is lowercased.

### 10.3 Glowing dual-legend on-screen keyboard **[V1 — Stage 2]**
Each keycap shows its QWERTY label plus the target character, and glows live on key presses. Modes: **Beginner** (all keys, default for a new user), **Compact** (only keys that differ from plain letters — the natural choice for Spanish), **Hidden**. The choice is remembered locally. The lobby also offers a short cheat-sheet and warm-up drill for the special keys.

### 10.4 Strictness **[V1]**
Grading is `NFC`-normalized and **case-insensitive** (`Shift` is excluded from units, and German capitalises nouns). **Accents are strict in Ranked**: `café` ≠ `cafe`, and `ñ` is never lenient. Optional accent leniency belongs to **Unranked only**, with the customizer (Stage 11).

### 10.5 OS soft-keyboard path **[Later — Stage 7]**
Soft keyboards give no usable `event.code`, so phones and tablets use a focused text input. **Ranked is open to both methods**; each run stores its **observed** `input_method` (`physical_mapped` | `os_keyboard`) rather than a device guess, because a tablet with a keyboard dock and a phone with a Bluetooth keyboard cannot be told apart by hardware queries. Usable `event.code` throughout → `physical_mapped`; composition, autocorrect, paste or swipe events, or a mix → `os_keyboard`.

- **Hints, not guarantees:** the input uses `autocomplete`, `autocorrect`, `autocapitalize` and `spellcheck` off; some Android keyboards and browsers ignore them.
- **Event rules (Ranked, every method):** reject `paste` and `drop` input and suggestion-replacement events. **Composition events are allowed** — Japanese, Korean, Hindi and Tamil are legitimately typed through them.

### 10.6 In-app touch keyboard **[Later — last]**
Render the layout data as tappable keys with the OS keyboard suppressed (`inputmode="none"`), feeding the same engine as physical keys. It would give identical behaviour everywhere (no autocorrect, paste or swipe) at the cost of touch ergonomics and slower typing; browser support for `inputmode="none"` needs testing.

---

---

## 11. Modalities & Modes

| Modality | Prompt → Answer | Status |
| :--- | :--- | :---: |
| **Text** | English gloss (+ pills) → type the target word | **[V1]** |
| **Image** | Image → type the target word | **[Later — Stage 8]** |
| **Audio** | Clip → type the target word (graded on reading) | **[Later — Stage 9]** |
| **Arithmetic** | Digits / math → type the target-language number word | **[Later]**, prompts and verification undefined (§14 #26) |
| **Target-language synonym clue** | Target-language synonym → type the word | **[Later]**, `initial Idea.md` only |
| **Voice / speech-to-text** | — | **[Cut]** from timed sprints; speaking practice belongs to Track A's Pronunciation Studio |

### 11.1 Image rules **[Later]**
- **One curated image per word** at first: keeps Ranked fair and the content job small (more per word only for Unranked rotation later).
- **Reaction time starts when the image has painted**, so a slow network never counts against the player. Images are pre-sized WebP on R2 with long cache headers; the next 5–8 are preloaded and decoded.
- **Mixed Ranked board:** images appear only for `is_visualizable` words, at a **fixed share per batch** chosen uniformly within each effort bin, so the §7.2 balance holds.
- **Sources:** Pixabay (photos) and OpenMoji (emoji). Pixabay's API terms disallow permanent hotlinking (images must be downloaded and hosted) and disallow systematic mass downloads, so seeding is curated, not a bulk script. OpenMoji is, as far as I know, CC BY-SA 4.0 — verify. Image licences must be verified before launch (§14 #22), and how `is_visualizable` is decided is open (#44).

### 11.2 Audio rules **[Later]**
- A **separate `60s Audio` preset**, never mixed into the Text + Image board (playback time and Bluetooth latency would make mixed timing unfair).
- **Autoplay** when the word appears (the Play click unlocks audio); decoded buffers for the next 5–8 clips; **typing is allowed during playback**; reaction time starts at audio start and the clock never pauses.
- **Replay key:** proposed `Enter` (auto-advance means Enter is never needed to submit) — to confirm. Replaying costs time naturally; no cap.
- **Clips:** trimmed of leading/trailing silence, about a second or less, loudness-normalised. Homophone-colliding words are excluded from the audio pool, or all homophones are accepted.
- **Voices:** third-party lists show `edge-tts` voices for all 10 Tier-1 languages (verify with a voice listing at seed time). The service is unofficial (it uses Edge's Read Aloud protocol), so redistribution terms are unclear (§14 #45). Japanese needs the kana reading as TTS input and Arabic needs vowelized input, and each language needs a listening check.

### 11.3 Customizer & length filter **[Later — Stage 11]**
The pre-sprint customizer (modality toggles, length filter, `120s`) is Unranked-only and not V1. The length filter applies to **`effort_units`** (typed length, not visual characters — `傘` is one character but two units); unranked batches use plain uniform sampling from the filtered pool; personal bests are keyed per config; a small filtered pool triggers a warning.

---

### 11.4 Script Drill **[Later — Stage 11]**
Speed practice for alphabets and syllabaries (kana, Hangul, Devanagari, Tamil, Arabic, Cyrillic), as an **Unranked / Zen** drill and never Ranked. Each item is a single character with one canonical sound, so it avoids the bare-Kanji ambiguity of §3.1. The prompt is the romanization or an audio clip and the answer is the typed character, which trains key locations — directly serving the goal of teaching real typing. Content is a separate `script_characters` set (character, script, romanization, kind, audio), **not** `vocabulary`, and a length filter cannot substitute for it. The pool toggles between all characters of a script and those unlocked in Track A's Script Primer (§15); one kana counts 1 unit. **Open:** whether a digraph such as `きゃ` is one item or two, how Hangul syllable blocks are counted (block or jamo), and which romanization standard is shown.

---

## 12. Build Stages

Stages 1–5 are the complete Spanish, Text-only V1 slice. The ladder, with per-stage falsifiable questions, a timeline and the full Stage 1–4 specifications, is in [`../Implementation/Reflex Arena — Initial Implementation, Spanish Pilot.md`](../Implementation/Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md).

| # | Stage | Scope |
|---|---|---|
| 1 | Engine core (client-only) | Layout schema, key-mapper, Spanish dead keys, grading, `effort_units`, Net Score |
| 2 | Sprint loop UI (client-only) | Lobby, countdown, timer, auto-advance, skip, hidden-tab rule, on-screen keyboard, results + skipped-word review |
| 3 | Words & balanced batches (backend) | Spanish Top-2,000 seed, stable word IDs, stratified batch builder |
| 4 | Sessions & submit | `/start`, `/begin`, `/next-batch`, `/submit`, the §8.1 checks, stored runs |
| 4.5 | Completed locally | [V2 selection, equivalent prompts and sprint usability](../Implementation/arena-acceptance.md#stage-45) |
| Deployment | Real Neon acceptance | Validate the deployed cross-site sprint and failure cases before Stage 5 |
| 5 | Leaderboard | Ranked `60s Standard`, best run per user, filter, details, soft email gate, speed ceiling enforced |
| 6 | Japanese | Stateful engine, JIS toggle, kana grading |
| 7 | OS-keyboard path | `input_method` detection, event rules |
| 8 | Image modality | Curated images, paint-timer, Text + Image board |
| 9 | Audio modality | Clip pipeline, `60s Audio` |
| 10 | Zen + Gauntlet | §7.5 |
| 11 | Unranked customizer | §11.3, Script Drill (§11.4) |
| 12 | More languages | Layouts and content as data |

**Relation to Track A.** This ladder's Stage 3 (the Spanish seed) is also the shared seed Track A builds on: TA-2 can use it once integrated, and the first cross-track flow (TA-7) needs Stage 2. The meeting points are listed in [`track-a-v1/track_a_v1.md`](track-a-v1/track_a_v1.md) §8; this doc's positions on the six flows are in §15.

**Backlog (not staged):** in-app touch keyboard, anti-cheat hardening (rate limits after Identity's queued stage, flag/shadow tooling, top-of-board manual review, heartbeat, answer hashing, throttling `/next-batch` to what the speed ceiling allows), the Closed pool once Track A exists, Arithmetic.

---

## 13. Known Limitations (Accepted)

Discussed and accepted, not loose ends:

- **Answers are visible to the client.** `accepted_answers` must reach the browser for `0ms` auto-advance, so a script can read them in the Network tab and type at human-like speed; server time cannot detect it. Hashing them would stop only casual copying (public word lists defeat it) and would break per-letter feedback. No browser typing site can be made fully unhackable without destroying UX.
- **Client-reported values can be forged:** `reaction_ms`, `deleted_units`, keystroke data. The server bounds them (time window, sum check, ceiling) but cannot prove them. Forging `deleted_units` can at most lift accuracy to 100%.
- **A bot typing at human cadence** passes every V1 check; the cadence-variance check was cut as too complex for too little gain.
- **No flagging or review machinery in V1.** Only physically impossible runs are rejected; suspicious ones are accepted.
- **Hidden-tab detection misses a visible side-by-side window.** Looking a word up and typing it is still slower than typing it directly.
- **Abandoned sessions are unlimited in V1** (logged only); rate limiting is an Identity post-milestone stage.
- **No partial credit.** The last active prompt is review-only (§5.4).
- **Coarse browser timers** (privacy modes can round timestamps heavily) may make honest timing look chunky; the generous ceiling and 500 ms slack absorb it.
- **Mixed input methods share one board;** the filter separates them but does not equalise them.
- **Hosted verification is pending.** Local PostgreSQL and HTTPS checks do not establish Neon pooling, reconnection or deployment behaviour.

---
- **CSP, CORS and the Origin allowlist are not anti-cheat controls.** They are browser-enforced and protect users from injected scripts; devtools, userscripts and non-browser clients are unaffected. CSP is still worth adding as general hardening.
- **The speed ceiling is log-only until Stage 5**, because no score is public before then.
- **Email delivery depends on the configured SMTP account** (Gmail with an App Password by default), so the Ranked email gate depends on it.
- **The vocabulary itself is not secret:** the words come from public, openly licensed sources, so scraping batches yields nothing that cannot be downloaded directly. The real exposure is a bot reading answers live, already accepted above.

---

## 14. Decision Register

Statuses: **Settled** (decided and reflected above) · **Awaiting** (needs approval or agreement) · **Open** (to decide when its stage becomes `next`).

### 14.1 Settled
| # | Question | Decision |
|---|---|---|
| 1 | Pilot language | Generic engine → Spanish pilot → Japanese → others as data |
| 2 | V1 pool | Open dictionary only (`pool` accepts only `open`, but is extensible — §15) |
| 3 | Auth path | `fastapi-users` interim; shipped (Foundational design notes) |
| 4 | Cross-origin auth | Settled by Identity: cookie by default, Bearer fallback for WebKit; the Arena uses the existing API client |
| 5 | Cold start | Manual pre-warm before demos; no pinger or Neon tuning for now |
| 6 | Mobile & input method | Ranked open to OS keyboards; per-run observed `input_method`; filter and history-based default |
| 7 | Net Score edge cases | Exclude skipped deletions from typing accuracy. Show the unfinished prompt in local review only. Keep scoring unchanged. |
| 8 | `deleted_units` forgery | Accepted (§13) |
| 9 | Skip lockout | None; end-of-sprint review; `event.repeat` guard + 250 ms cooldown |
| 10 | Timer start & window | `/begin`; two-sided window; hidden-tab rule (1.5 s) |
| 11–12 | Anti-cheat set; flagged runs | §8.1 checks; cadence check cut; no flagging in V1; CSP/CORS are not anti-cheat controls |
| 13 | Submit failure | Retry + `localStorage`; ~60 s upper window; re-login on rejection (§8.3) |
| 14 | Strictness | Case-insensitive; accents strict in Ranked; leniency Unranked-later |
| 16 | Accented letters | Dead key (`Quote` then vowel), `ñ` on `Semicolon`; units = keystrokes; deleting an accented character costs its 2 units |
| 19 | Prompt language | English glosses only; English assumed native; no `native_language` in V1 |
| 20 | Batches | §7.2 stratified batches and acceptance test |
| 21 | Word IDs and pool versions | UUIDv5 over `(language_code, target_word, reading, sense_tag)` with `sense_tag = "{pos}.{n}"` and empty Spanish reading. Preserve historical V1. New starts use approved V2 when available. Keep future boards separated by frozen version. |
| 22 | Licensing | [Data licence](../../DATA_LICENSE.md) and [credits](../../THIRD_PARTY_NOTICES.md) for the accepted snapshot. Verify public notices and in-app credits before launch. |
| 23 | V1 modalities | Text only; Image, then Audio |
| 24 | Durations | V1 30 s / 60 s; `120s` Later; `180s` cut |
| 28 | Stage 3 schema | `vocabulary` + pool tables only; run tables in Stage 4 |
| 33 | Tests | Stage 1 Vitest tests on pure modules approved; more may be added |
| 36 | Run foreign key | No cascade until hard delete exists; deactivated users handled at read time |
| 39 | Spanish variant | One `es` pool; regional synonyms via `accepted_answers`; units follow the typed variant (§2.1) |
| 40 | Struggling detection | Not in V1; per-word results are stored for later |
| 41 | Tuning constants | 3 s countdown, 250 ms skip cooldown, 1.5 s hidden threshold (adjustable) |
| 48 | Pool construction | §3.1: lemma-based content words; exclude function-word ambiguity, split other ambiguous forms equally; primary sense only |
| 49 | Hint backfill | Passes 1–2, then hand-fix leftovers from a review file; LLM pass Later |
| 50 | Per-word log storage | JSONB `word_log` on `sprint_runs`; child table only if Track A needs per-word queries |
| 51 | Speed ceiling | Logged in Stage 4; enforced from Stage 5 (§8.1) |
| 52–54 | Modes, email gate, lifecycle | `unranked_timed` and `ranked`; gate at `/start`; `issued` → `begun` → `submitted`, `/begin` within 10 min, window −2 s / +60 s |
| 55–56 | Open sessions; `/next-batch` | One open session per user; sequential batches, after `/begin`, at most 10 |
| 57 | Mismatch handling | Score as unsolved and log; reject only structural violations (§8.1) |
| 58 | Rounding | Half up in both languages |
| 59 | Server unreachable | Retry states, no local fallback (§8.3) |
| 60 | Neon | Stage 4 closes locally. Deployment follows Stage 4.5. Real Neon and cross-site verification remain mandatory before Stage 5 (§8.5). |
| 61 | Stage 4 tests | Approved new backend, parity, sampling, retry and cross-site tests. Existing oracles remain unchanged. |
| — | Stage 4.5 | Use minimum accepted effort for Ranked skips and actual spelling for solves. Separate timed release membership from Track A eligibility. Display solved-only timing and leave unscored prompts out of grading. |
| 43 | Identity | Approved active-only export alongside verified current_user. Arena checks verified email at Ranked start only. |
| — | Stage 1–2 behaviour | `Esc` pressed twice quits (banner, clock keeps running); focus loss shows an overlay and does not void; on-screen keyboard defaults to Beginner; fixtures shuffled |
| — | Endless, customizer, images, audio | Checkpoints dropped from V1; Zen + Gauntlet and the customizer Later; §11 rules; in-app touch keyboard last |

### 14.2 Awaiting
| # | Item | Needed from |
|---|---|---|
| — | Stage 2 on-screen keyboard geometry and warm-up drill | Confirmation once seen (proposed in the ladder) |

### 14.3 Open
| Stage | Open questions |
|---|---|
| 4.5 follow-up | Fluent review of refills, ambiguous senses and regional cues is deferred. Any new cognate limit needs a measurable definition and fresh fairness checks. |
| 5 | #27 timeframes (All-Time only vs. plus Weekly) and the best-run rule; #34 guests / signed-in only; #35 display-name and profile fields; display of deactivated users' rows |
| 6 | #15 kana-only answers; #18 ANSI/JIS collision check |
| 7 | Soft-keyboard sign-off; #29 baseline per input method |
| 8 | #22 image licences; #44 how `is_visualizable` and curation work; the fixed image share per batch |
| 9 | #45 TTS licensing, voice per language, QA process; homophone policy; replay key |
| 10 | #46 Gauntlet fail / skip / rank / verify rules |
| 11 | #47 customizer scope; #26 Arithmetic in or out; Script Drill details (§11.4) |
| 12 | #17 Tamil / Hindi / Arabic layouts; per-language licensing and native checks |
| Global | #30 accessibility stance; #31 service-worker cache split; #32 observability; #37 rate-limit values (Identity's queued rate-limiting stage); Track A items in §15 |

---

## 15. Track A Interlocks

The six data flows are defined in [`track-a-v1/track_a_v1.md`](track-a-v1/track_a_v1.md) §7; that doc is their home. This section records only **the Arena's position** on each; the cross-track contract still needs both owners' sign-off.

| Topic | Arena position |
| :--- | :--- |
| `vocabulary` ownership and word IDs | `Content` owns it. Arena Stage 3 creates the table first with the Arena columns; Track A adds its own later. The ID basis is §14 #21 — the Track A lead approved the schema. |
| Flow 1 — studied pool | No Closed pool in V1. Track A defines what counts as "unlocked"/studied; the `pool` parameter stays extensible (`open`, later `studied` and `deck:<id>`). |
| Flow 2 — custom-deck pool | Later; same `pool` extension. |
| Flow 3 — telemetry to FSRS | V1 writes **nothing** to Track A. Step 4 of the wire contract (§8) is conditional on mode per §6.2: Ranked and Arithmetic never write; Zen and Unranked-Closed do; Open only after the opt-in. The Arena's preference is that writes go through `Immersion`'s public functions, not direct table access (Track A's agreement is still needed). How reflex telemetry becomes an FSRS rating is open. |
| Flow 4 — reflex stats / `is_struggling` | V1 stores the full per-word log in `sprint_runs.word_log` (§8.2), so "Graduated Words" can be computed later; the `is_struggling` flag itself is not computed in V1. |
| Flow 5 — "Add to Study Deck" | Hidden. Neither a deck write nor example sentences are part of the current Arena results. |
| Flow 6 — slow-reflex words | Later. |
| Images and audio | One canonical image per word for Ranked; Track A's per-word rotation conflicts, so `word_images` needs a canonical flag. One asset pipeline and one licence policy (§14 #22, #44, #45). |
| Script Primer and layouts | The Arena's layout data and on-screen keyboard are reusable by the Primer; do not build a second layout set. Script Drill (§11.4) would share a `script_characters` dataset with the Primer. |
| Mobile policy | Unreconciled: the Arena plans an OS-keyboard path (Stage 7); Track A hard-blocks mobile. Needs one app-wide decision. |
| Profile fields | `native_language`, display name and `ja_input_mode` have no home yet (`profiles` is unbuilt) — §14 #35. |

---

## 16. Rendering Note

Formulas use fenced `math` blocks, GitHub's most robust math syntax. Avoid literal currency dollar signs in prose (write "zero-dollar"): a bare dollar sign can pair with a later one and silently turn ordinary text into a broken math span. Escape any needed dollar sign as a backslash-dollar.
