# Reflex Arena — Initial Implementation, Spanish Pilot

Dec 11, 2026 · main

Target design: [`../Proposal/reflex_arena.md`](../Proposal/reflex_arena.md) — read it first; this doc does not repeat it. It records **what is being built now**: a language-agnostic engine proven on Spanish, **client-only first** (no server, no database, no account), so the core feel and rules are tested before any backend exists. Stages 1–2 are specified in full; Stages 3–12 are queued and detailed only when they become `next`.

## 1. Scope and Decision

**Decision: build the Arena stage by stage, template-first, Spanish first, Text modality only, Open pool only.** A generic engine (layout data → input engine → grading → scoring) is written once as pure TypeScript and proven on Spanish; Japanese (Stage 6) then tests whether the abstraction holds for a stateful input method; other languages follow as data.

**Why client-only first.** Stages 1–2 need no authentication, no network, and no Identity work, so they run in parallel with the Identity ladder and answer the questions that matter most — does the key-mapper work, does the loop feel instant, is the scoring right — fastest. The server (Stages 3–5) is added on rules already proven locally.

## 2. Falsifiable Questions

- **Ladder:** can a player type Spanish words, accents included, through the key-mapper and get graded and scored correctly with instant auto-advance — before any server exists?
- **Stage 1:** is every Spanish test word, including `ñ`, `á é í ó ú` and `ü`, graded correctly with the right `effort_units` from `event.code` sequences alone?
- **Stage 2:** does the sprint loop take roughly 10 keystrokes per second with no dropped input, and does the clock stay within about 100 ms of wall-clock over a 60 s run, including one with a backgrounded tab?

Each stage is `done` only when its question is answered by a running check, not by reading the diff (`AGENTS.md`).

## 3. Stage 1 — Engine Core (client-only)

**Deliverables:** pure TypeScript modules (no Vue imports) plus the Spanish layout and fixtures.

**Layout** (proposed; follows the repo's existing `src/lib/<area>/` pattern):

```text
Source-code/Frontend/src/lib/arena/
  types.ts            word, result and layout types
  layouts/es.ts       Spanish layout data (§3.1)
  input-engine.ts     key events → typed buffer, dead-key state, deleted units
  effort.ts           effortUnits(typed, language)
  grading.ts          NFC + case-insensitive, accent-strict match against accepted answers
  scoring.ts          scoreRun(words) → Net Score, accuracy, skips (§3.4)
  fixtures/es-words.ts, fixtures/effort-vectors.json
Source-code/Tests/Frontend/arena-*.spec.ts     (flat, like the existing specs)
```

### 3.1 Spanish layout data
`KeyA`–`KeyZ` → `a`–`z`; `Semicolon` → `ñ`; `Quote` → acute dead key; `Shift`+`Quote` → diaeresis dead key; `Backspace` deletes; `Tab` is reserved for Stage 2 (skip); `IntlBackslash`, digits and other punctuation are ignored. Output is lowercased. Proposal §10.2 is the source of truth.

### 3.2 Dead-key rules
| Situation | Result |
|---|---|
| acute pending + `a e i o u` | `á é í ó ú` (2 units) |
| diaeresis pending + `u` | `ü` (2 units) |
| any accent pending + a non-matching key | accent dropped, key processed normally, 1 deleted unit |
| accent key pressed again, or `Backspace` while pending | pending cancelled, 1 deleted unit |
| `Backspace` with nothing pending | last character removed; deleted units = that character's units (1, or 2 for accented vowels and `ü`) *(assumed default — confirm)* |

### 3.3 `effortUnits`, grading and parity
- `effortUnits(typed, 'es')` = letters and `ñ` 1 each, accented vowels and `ü` 2 each. `café` = 5, `año` = 3, `pingüino` = 9 (proposal §2). Units follow the typed accepted variant (§2.1).
- Grading: `NFC` + `toLocaleLowerCase('es')` on both sides; accents and `ñ` strict; auto-advance fires the instant the buffer equals an accepted answer. If one accepted answer is a prefix of another (`auto` / `automóvil`), the shorter wins — acceptable, they are equivalent answers.
- `fixtures/effort-vectors.json` (`typed string → units`) is the **shared parity source**: the Python seeder/server reuses it in Stage 3/4 so client and server cannot drift.

### 3.4 `scoreRun`
Inputs are per-word results `{word_id, typed_answer, reaction_ms, deleted_units, is_skipped, effort_units}`. Rules (proposal §5): `solved_units` sums the units of solved words; `deleted_units` counts only words that end solved (skipped and unfinished words are logged but excluded); a word half-typed at the end is ignored entirely; `skip_penalty = max(2, ceil(0.5 × canonical effort_units))` per skip; `Net Score = max(0, round(solved_units × accuracy − Σ penalties))`; tie-breakers per §5.3.

### 3.5 Fixtures
About 50 Spanish words `{id, prompt, pos?, context_hint?, answer, accepted_answers[], effort_units}` covering plain words, each accent, `ñ`, `ü`, short and long words, a synonym set with different lengths (`coche` / `carro` / `auto`), and a prefix pair.

### 3.6 Tests (approved; more may be added)
Vitest on the pure modules: key sequences → typed text for every accent and every dead-key edge case in §3.2; grading (`NFC`, case, accent strictness, synonyms); `effortUnits` vectors; `scoreRun` tables covering the skipped-word, unfinished-word and accuracy rules; deletion counting. Existing specs are not modified (Axiom 5).

### 3.7 Manual checklist (record results in this section)
- `event.code` for `Semicolon`, `Quote`, letters and `Shift`+`Quote` in Chrome, Firefox, Edge and Safari desktop (MDN marks `code` as not Baseline).
- With the **US-International** OS layout active (dead keys on): does `preventDefault` on `keydown` stop the OS composing accents behind our back?
- With a **Japanese IME enabled**: do key events still arrive with usable `code` values?
- A Spanish ISO keyboard, if one is available: `ñ` key reports `Semicolon`.

**Done when:** all approved tests pass, the checklist is recorded, and the Stage 1 question is answered.

## 4. Stage 2 — Sprint Loop UI (client-only)

Route `/app/arena` inside the existing signed-in layout. **No network calls, no persistence.** Words come from the Stage 1 fixtures in shuffled order without repeats; Stage 3 replaces that with server batches.

| Part | Behaviour |
|---|---|
| **Lobby** | Language Spanish; mode Unranked Timed; duration `30s` / `60s`; keyboard-guide cheat-sheet and a short warm-up drill on the special keys |
| **Countdown** | 3 s (tunable) |
| **Prompt card** | English gloss large, plus `[pos]` / `context_hint` pills only when non-null (proposal §3.3) |
| **Timer** | Timestamp-based (`performance.now()`), never tick-counting, so background throttling cannot drift it |
| **Auto-advance** | `0ms`; the word changes the instant the buffer matches |
| **Skip** | `Tab` (`preventDefault`); ignore `event.repeat`; 250 ms cooldown (tunable); no reveal during the sprint |
| **Quit** | `Esc` returns to the lobby with no result *(assumed default — confirm)* |
| **Hidden tab** | Page hidden more than 1.5 s in total (`visibilitychange`) voids the run with a message |
| **Focus lost** | A "click to refocus" overlay; does not void the run *(assumed default — confirm)* |
| **On-screen keyboard** | Dual-legend, glows on key presses; **Beginner** (default) / **Compact** / **Hidden**; choice kept in `localStorage` |
| **Results** | Net Score, words solved, accuracy, skips, and the **skipped-word review** with full disambiguated form (`Add to Track A Study Deck` arrives with Track A) |

Constants live in one config object so tuning needs no code changes.

**Tests:** the timer and hidden-tab logic with fake timers, and the results aggregation, as pure units (approved tests); the keystroke-throughput and clock-drift checks are manual with a recorded outcome.

**Done when:** a full 30 s and 60 s sprint can be played in Chrome, Firefox and Safari desktop, the throughput/drift checks are recorded here, and the Stage 2 question is answered.

## 5. Build Ladder

Exactly one stage is `current`.

| Stage | Scope | Status |
| --- | --- | --- |
| 1 | Engine core, client-only (§3) | **current** |
| 2 | Sprint loop UI, client-only (§4) | next |
| 3 | Words & balanced batches, backend: Spanish Top-2,000 seed, stable word IDs, stratified batch builder | queued — gated by proposal §14 #20, 21, 22, 28, 40, 48 (proposed defaults awaiting confirmation) |
| 4 | Sessions & submit: `/start`, `/begin`, `/next-batch`, `/submit` + proposal §8.1 checks | queued — needs the shared `current_user` export agreed with Identity |
| 5 | Leaderboard: Ranked `60s Standard` (Text), best run per user, input-method filter, soft email gate | queued — needs #27, 34, 35, 36 |
| 6 | Japanese: stateful engine, Romaji / JIS toggle, kana grading | queued |
| 7 | OS-keyboard path and per-run `input_method` | queued |
| 8 | Image modality | queued |
| 9 | Audio modality | queued |
| 10 | Zen + Gauntlet | queued |
| 11 | Unranked customizer (length filter, `120s`) | queued |
| 12 | More languages as data | queued |

Per-stage questions for 3–12 are listed in [proposal §14](../Proposal/reflex_arena.md#14-decision-register) and are answered when a stage becomes `next`.

## 6. Dependencies on Identity & Auth

Stages 1–3 have none. From the Identity ladder as it stands: Stages 1 and 3–6 are marked done (including `GET /users/me`), a `fastapi_users.current_user(active=True)` dependency and `current_verified_user` exist in `identity/routes.py`, and the hybrid cookie / Bearer transport handles Safari — the Arena calls the API only through the existing client. Its Stage 2 row (cross-site proof on the deployed split) is still marked `current`. Before Arena **Stage 4**: agree a named shared dependency export with the Identity builders. Before **Stage 5**: the display-name field and the email provider.

## 7. Assumed Defaults to Confirm

These were set to keep Stages 1–2 unblocked and are not yet explicitly approved: deleting an accented character costs its 2 units; `Esc` quits without a result; losing focus shows an overlay instead of voiding; the keyboard defaults to Beginner mode; fixtures are served in shuffled order.

## 8. Baseline (Axiom 6)

Verified 2026-12-11 on `main` (`5ee6624`): backend 89 passed against a real local Postgres 16 (not Neon); frontend 124 passed across 17 files; the Playwright cross-site E2E was not run. Stage 1 adds only new files, so any later failure is attributable. Re-run before starting each stage.
