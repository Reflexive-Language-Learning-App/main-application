# Reflex Arena — Initial Implementation, Spanish Pilot

21 December 2026 · Spanish pilot · Updated 30 December 2026

**Stage 4.5 passed locally.** [Acceptance](arena-acceptance.md) · [Deployment checklist](arena-deployment.md#deployment-checklist) · [Spanish release setup](../../Source-code/Backend/extra_content/ARENA_V2.md)

The [proposal](../Proposal/reflex_arena.md) describes the target design. This ladder records how the Spanish text pilot progressed from a client-only engine to server-verified sprints. Sections 3–6 retain the stage history. Section 6.1 describes the current release.

## 1. Scope and Decision

**Build the Arena stage by stage, template-first, Spanish first, Text modality only, Open pool only.** A generic engine (layout data → input engine → grading → scoring) is written once as pure TypeScript and proven on Spanish; Japanese (Stage 6) then tests whether the abstraction holds for a stateful input method; other languages follow as data.

**Why client-only first.** Stages 1–2 need no authentication, network or Identity work, so they run alongside everything else and answer the questions that matter most — does the key-mapper work, does the loop feel instant, is the scoring right — fastest. The server (Stages 3–4) is added on rules already proven locally. Stage 3 needs only the shared `effort-vectors.json` from Stage 1, not its code.

## 2. Falsifiable Questions

Each stage is `done` only when its question is answered by a running check, not by reading the diff (`AGENTS.md`).

| Stage | Question |
|---|---|
| Ladder | Can a player type Spanish, accents included, through the key-mapper, get graded and scored correctly with instant auto-advance, and have that result verified and saved by a server? |
| 1 | Is every Spanish test word, including `ñ`, `á é í ó ú` and `ü`, graded correctly with the right `effort_units` from `event.code` sequences alone? |
| 2 | Does the loop take about 10 keystrokes per second with no dropped input, and does the clock stay within about 100 ms of wall-clock over a 60 s run, including one with a backgrounded tab? |
| 3 | Does re-seeding leave every word ID unchanged, and do 100,000 simulated batches give about-uniform word frequency and a narrow effort band? |
| 4 | Does a local browser run match independent scoring, do invalid logs fail without a save, and do retries return exactly one result? |
| 4.5 | Can learners distinguish the flagged prompts and select the intended mode without repeated equivalent questions or regressions in scoring and sampling? |
| Deployment | Do cross-site authentication, score parity, rejection and exactly-once persistence hold on the deployed app with real Neon? |

## 3. Stage 1 — Engine Core (client-only)

**Deliverables:** pure TypeScript modules (no Vue imports), the Spanish layout, and fixtures. Proposed layout, following the repo's `src/lib/<area>/` pattern:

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
`KeyA`–`KeyZ` → `a`–`z`; `Semicolon` → `ñ`; `Quote` → acute dead key; `Shift`+`Quote` → diaeresis dead key; `Backspace` deletes; `Tab` and `Esc` belong to Stage 2; `IntlBackslash`, digits and other punctuation are ignored. Output is lowercased. [Proposal §12.2](../Proposal/reflex_arena.md#10-input-methods--keyboard) is the source of truth.

### 3.2 Dead-key rules
| Situation | Result |
|---|---|
| acute pending + `a e i o u` | `á é í ó ú` (2 units) |
| diaeresis pending + `u` | `ü` (2 units) |
| any accent pending + a non-matching key | accent dropped, key processed normally, 1 deleted unit |
| accent key pressed again, or `Backspace` while pending | pending cancelled, 1 deleted unit |
| `Backspace` with nothing pending | last character removed; deleted units = that character's units (1, or 2 for accented vowels and `ü`) |

Examples: `KeyC KeyA KeyF Quote KeyE` → `café`, 5 units, 0 deleted. `Quote KeyT` → `t`, 1 deleted unit (the stray accent). Typing `café` then `Backspace` leaves `caf` and adds 2 deleted units.

### 3.3 `effortUnits`, grading and parity
- Letters and `ñ` 1 each, accented vowels and `ü` 2 each: `café` = 5, `año` = 3, `pingüino` = 9 (proposal §2). Units follow the **typed accepted variant** (§2.1): prompt *car* with `coche` (5), `carro` (5), `auto` (4) scores 5 or 4 depending on what was typed.
- Grading: `NFC` + `toLocaleLowerCase('es')` on both sides; accents and `ñ` strict; auto-advance fires the instant the buffer equals an accepted answer. If one accepted answer is a prefix of another (`auto` / `automóvil`), the shorter wins — they are equivalent answers.
- `fixtures/effort-vectors.json` (`typed string → units`) is the **shared parity source**: Stages 3–4 reuse it in Python so client and server cannot drift.

### 3.4 `scoreRun`
The server derives the Ranked skip cost from the frozen accepted answers. The client uses the same issued list. Unranked skips have no penalty. Previously saved runs retain their recorded scores. Deploy both sides together between sessions.

Per-word input `{word_id, typed_answer, reaction_ms, deleted_units, is_skipped, effort_units}`; rules are proposal §5 (deletions on skipped or unfinished words excluded, unfinished last word excluded from scoring, `skip_penalty = max(2, ceil(0.5 × minimum accepted effort_units))`, tie-breakers per §5.3). Rounding is half up. Worked example: 40 words touched at 6 units, 38 solved, 2 skipped, 12 deleted units → solved 228, accuracy 228 ÷ 240 = 0.95, penalties 2 × 3 = 6, Net Score `round(228 × 0.95 − 6)` = **211**.

### 3.5 Fixtures and tests
About 50 Spanish words `{id, prompt, pos?, context_hint?, answer, accepted_answers[], effort_units}` covering plain words, each accent, `ñ`, `ü`, short and long words, a synonym set with different lengths, and a prefix pair. The word list and expected values live in the code and test files, not here.

**Approved tests** (Vitest on the pure modules; more may be added): key sequences → typed text for every accent and every §3.2 edge case; grading (`NFC`, case, accent strictness, synonyms); `effortUnits` vectors; `scoreRun` tables covering the skipped-word, unfinished-word and accuracy rules; deletion counting. Existing specs are not modified (Axiom 5).

### 3.6 Manual checklist (record results here)
- `event.code` for `Semicolon`, `Quote`, letters and `Shift`+`Quote` in Chrome, Firefox, Edge and desktop Safari (MDN marks `code` as not Baseline).
- With the **US-International** OS layout active (dead keys on): does `preventDefault` on `keydown` stop the OS composing accents behind our back?
- With a **Japanese IME enabled**: do key events still arrive with usable `code` values?
- A Spanish ISO keyboard, if available: the `ñ` key reports `Semicolon`.

**Done when:** the approved tests pass, the checklist is recorded, and the Stage 1 question is answered.

## 4. Stage 2 — Sprint Loop UI (client-only)

Route `/app/arena` inside the existing signed-in layout. **No network calls, no persistence.** Words come from the Stage 1 fixtures, shuffled without repeats; Stage 4 swaps in server batches.

| Part | Behaviour |
|---|---|
| **Lobby** | Language Spanish; mode Unranked Timed; `30s` / `60s`; keyboard cheat-sheet; optional warm-up drill (below) |
| **Countdown** | 3 s |
| **Prompt card** | English gloss large, plus `[pos]` / `context_hint` pills only when non-null (proposal §3.3) |
| **Timer** | Timestamp-based (`performance.now()`), never tick-counting |
| **Auto-advance** | `0ms`; the word changes the instant the buffer matches |
| **Skip** | `Tab` (`preventDefault`); ignore `event.repeat`; 250 ms cooldown; no reveal during the sprint |
| **Quit** | `Esc` shows a non-blocking banner "Press Esc again to quit" for 2 s; a second `Esc` inside it returns to the lobby with no result. Typing continues and the clock keeps running. There is no pause. |
| **Hidden tab** | Page hidden more than 1.5 s in total (`visibilitychange`) voids the run with a message |
| **Focus lost** | On window `blur`, an overlay "Keyboard focus lost — click the page to keep typing (the clock is still running)"; removed on `focus`; never voids the run |
| **Results** | Original client-only summary with skipped words. See §6.1 for the current review filters, timing and typing accuracy. |

**On-screen keyboard (proposed geometry — confirm once seen).** An ANSI-shaped, three-row letter keyboard including the `;` and `'` keys. Each keycap shows its QWERTY label with the target character; `;` shows `ñ` large and `;` small, `'` shows `´` (and `¨` while `Shift` is held). Keys glow for ~150 ms on press, and a pending accent glows until resolved. **Beginner** (default) shows all keys, **Compact** shows only `;` and `'` plus a hint line "´ + a e i o u", **Hidden** shows nothing; the choice is kept in `localStorage`. Legends come from layout data.

**Warm-up drill (proposed — confirm once seen).** About 10 untimed, unscored prompts: `ñ`, `á`, `é`, `í`, `ó`, `ú`, `ü`, then `año`, `café`, `pingüino`. Optional and skippable.

Constants (3 s, 250 ms, 1.5 s, 2 s banner, durations) live in one config object. **Tests:** timer and hidden-tab logic with fake timers, plus the Esc-twice and results aggregation as pure units; throughput and clock-drift checks are manual with the outcome recorded here.

**Done when:** a full 30 s and 60 s sprint plays in Chrome, Firefox and desktop Safari, the throughput and drift results are recorded, and the Stage 2 question is answered.

## 5. Stage 3 — Words & Balanced Batches (backend, no endpoints)

All decisions are settled in proposal §14 (#20, 21, 22, 28, 40, 48, 49).

**Deliverables** (implemented): `vocabulary` in the shared `Content` module, the pool tables and the batch builder in `reflex_arena`, an idempotent seed script, a Python `effort_units`, and the simulation. **No public endpoints** — Stage 4 exposes them.

- **`vocabulary`:** `id` (UUIDv5), `language_code`, `target_word` (canonical answer), `reading` (nullable), `sense_tag`, `pos`, `primary_english_gloss`, `context_hint` (nullable), `accepted_answers` (JSONB), `grapheme_count`, `effort_units`, `frequency_rank`, `source`. Unique on `(language_code, target_word, reading, sense_tag)`.
- **Pool tables:** a pool row (`pool_version`, language, effort-bin edges) and its members. Stage 3 established frozen V1. See §6.1 for V2 selection.
- **Seed pipeline:** frozen `wordfreq` ranking → Kaikki form-of lemma mapping → per-lemma frequency (omit forms with competing function-word readings, split remaining ambiguous forms equally) → keep nouns, infinitive verbs, adjectives, adverbs → rank → first 2,000 → glosses, `accepted_answers`, units → collision detection and `context_hint` passes 1–2 → hand-fixed review file for leftovers.
- **ID example:** `uuid5(NAMESPACE, "es|tener||verb.1")` — the same inputs give the same ID in every environment; a corrected spelling creates a new entry.
- **Batch builder:** a pure function `build_batch(pool, rng, exclude_ids, size=30)` — 3 effort bins at the pool's quantiles, a proportional quota per bin by randomized rounding, uniform sampling without replacement inside each bin. A seeded RNG makes tests reproducible.
- **Acceptance (simulation):** over 100,000 batches each word's frequency is within ±10% of expected, and 95% of batch totals are within ±10% of the mean.
- **Parity:** the Python `effort_units` passes `effort-vectors.json`.

**Verified.** The approved tests cover stable IDs, parity, batch properties, simulation and idempotent import. The vocabulary review covers the first 100 entries and a separate sample of 50.

**Done.** The Track A lead approved the schema. The project owner accepted the corrected Spanish V1 pool on 21 December 2026. See [evidence, limitations and handoff](arena-acceptance.md#stage-3).

### Stage 3 quality check and Track A handoff

**Quality check.** Can we remove frequency credited to verbs by ambiguous forms such as *una*, *como* and *para*, retain the other attested forms, and still pass the exposure and effort thresholds? Compare the previous and corrected candidates on the same input snapshot. Inspect the quality report, review the top 100 and the independent sample of 50, and import the reviewed snapshot twice on a fresh database. Keep an existing development V1 separate. A published version stays frozen.

**Recommendation for the Track A lead (TA-3).** When choosing ten *new* words for beginners, try a soft target of four nouns, three verbs, two adjectives and one adverb. Use other eligible words to fill any gap. Keep due reviews on the scheduling algorithm and never postpone a review to meet a target. Compare variety and completion against frequency-only selection before adopting the preference. Track A owns that decision. Arena keeps frequency-based membership and effort-based batches, with no part-of-speech quotas.

The shared contract remains Content's `make_word_id` and the `vocabulary` table. For reproduction and private snapshot import see [the backend guide](../../Source-code/Backend/extra_content/ARENA_STAGE3.md).

## 6. Stage 4 — Sessions & Submit

Rules are in [proposal §8](../Proposal/reflex_arena.md#8-wire-contract--layered-anti-cheat-resolves-decisions-1--2); this section holds only what is needed to build.

| Call | Request | Success | Errors (`{detail: CODE}`) |
|---|---|---|---|
| `POST /sprints/start` | `{language_code, mode, duration_s}` | `{session_id, words: [...]}` — the first 30-word batch with `word_id`, `prompt`, `pos`, `context_hint`, `accepted_answers` | `EMAIL_NOT_VERIFIED` (Ranked only) |
| `POST /sprints/{id}/begin` | — | `{begin_at, server_now}`; idempotent | session not found, owned by another user, or older than 10 min |
| `POST /sprints/{id}/next-batch` | `{batch_index}` | next batch; indexes are server-assigned and sequential | not begun; more than 10 batches; wrong owner |
| `POST /sprints/{id}/submit` | `{words: [{word_id, typed_answer, reaction_ms, deleted_units, is_skipped}], input_method}` | `{net_score, solved_units, deleted_units, accuracy, skips, words_solved, mismatches, units_per_sec}`; a repeat returns the stored result | wrong owner, outside the window, unissued word, time budget exceeded |

**Backend:** `sprint_sessions` and `sprint_runs` as in proposal §8.2 (JSONB `word_log`), revision `7e19b27dc401` after Track A `d41f7a9c2b10`; constants in config (10 min, −2 s / +60 s, 10 batches, 500 ms slack, ceiling flag **off**). Auth uses the Identity user dependencies; Ranked checks verification only at start.

**Frontend:** the Stage 2 loop is reused. The fixture queue becomes an API-backed queue (the buffer rule is `remaining <= 15`), every call goes through the existing API client, the retry states follow proposal §8.3, and the results screen shows the **server's** numbers with a short note if they differ from the local ones.

**Stage 4 entry.** Identity exposes `active_account` (account ID and verification status) alongside Track A’s unchanged verified `current_user`. Unranked supports 30 or 60 seconds. Ranked requires a verified account at start and lasts 60 seconds. Leaderboards and speed enforcement remain in Stage 5.

**Implementation contract.** Prefix all four calls with `/api/reflex-arena`. Batch zero comes from start. The client requests the next sequential index and repeats it after a lost response. Return canonical `answer` and `effort_units` alongside accepted variants. At ten batches, let the clock finish without recycling. A new start replaces a live session. Derive expiry from timestamps. A submitted session replays its stored result for the owner even after expiry.

Submit an exact ordered prefix, including skips and excluding the unfinished prompt. An empty prefix is valid. Record prompt-to-action milliseconds, partial skipped input and solved effort per full sprint second. Physical mapped input only. Retry after 1, 2, 4 and 8 seconds. Pending data is scoped by user and expires after 24 hours on recovery. The server never extends its +60 second deadline for new saves.

**Local acceptance.** See [Stage 4 evidence](arena-acceptance.md#stage-4). Decision #60 reserves hosted acceptance for [deployment](arena-deployment.md).

**Session requirement — canonical answers.** Track both issued UUIDs and NFC-normalized, case-folded canonical spellings across all batches, including skipped words. Keep accents significant. Two senses of `mejor` can have separate learning histories but must share a single appearance limit per sprint. Select at most one occurrence per spelling, including within the first batch. Preserve distinct vocabulary IDs and frozen membership. If eligible spellings run out, fail explicitly without reissuing a word. Test a same-batch collision, a later refill, case and combining marks, and exhaustion. Rerun the exposure and effort simulation and check multi-batch sessions before accepting the new sampler. Stage 3 originally excluded IDs only.

**Approved test scope (#61):** backend — every reject path (wrong owner, replay returns the original, early and late submit, unissued word, blown time budget), mismatch scoring, one open session per user, `/begin` timeout, `/next-batch` order and limit, the unverified-email block at `/start`, parity vectors, half-up rounding; one Playwright happy-path E2E on the cross-site setup the Identity work established.

### 6.1 Stage 4.5 — Spanish V2 and the sprint interface

**Done locally on 30 December 2026.** [Acceptance evidence](arena-acceptance.md#stage-45) covers the reviewed release, session selection and user interface. Fluent review of ambiguous senses remains open.

#### Catalogue and session boundaries

Content owns vocabulary identity. The [offline pipeline](../../Source-code/Backend/extra_content/CONTENT_PIPELINE.md) starts from the reviewed V1 seed, screens senses and separates timed eligibility from learning eligibility. Reuse a UUID for the same sense. Give a changed meaning its own identity and retain the prior progress and history. Never infer a progress transfer from a shared spelling.

Immersion keeps the original C lesson selection plus 84 refills. The same sense in multiple topics shares one progress record. Arena uses 2,000 frozen C.3 members. A shared identity can have different cues and accepted spellings in the two exercises. Read the Arena prompt, hint, answers and effort from the session's pool. Never overwrite the learning presentation with an Arena edit.

Both modes select approved V2 for new starts when available. A missing or unrecognised V2 manifest or an explicit V1 override can leave starts on V1. Check the actual session version before release. Refills and grading keep the original pool. Exclude repeated canonical spellings and equivalent tasks (normalised cue, part of speech and hint) within and across batches. Keep the original batch for retries.

#### Scoring and feedback

Ranked skips cost half the minimum accepted typing effort, rounded up with a floor of two. Solves earn the effort of the spelling actually entered. For “to find”, *hallar* earns six and *encontrar* earns nine. Either prompt costs three to skip. Unranked skips cost zero. Batch balancing still uses canonical effort.

| Screen | Behaviour |
|---|---|
| Lobby | Start in Unranked with 30s or 60s. Ranked locks 60s and explains the email gate and skip cost. Practice is unsaved. |
| Input | The physical keyboard guide groups ñ, accented vowels and ü. A plus sign means press together. An arrow means release before the next key. Beginner, Compact and Hidden control the preview. Track A keeps the shared mapping. |
| Sprint | Separate the cue, part of speech and hint. Preserve punctuation in the issued cue and require accents. The final active prompt can be reviewed even if no key was pressed. No prompt is added while waiting for a refill. |
| Results | Show the server score for saved runs. Needs Review contains skips and the unfinished word. Solved shows the accepted spelling typed. All Words preserves encounter order. A timeout adds no skip, penalty or submission event. Older pending summaries may contain only skips. |
| Typing Accuracy | Divide solved effort by solved effort plus deletions on solved prompts. Display **—** when the denominator is zero. The stored convention and score remain unchanged. |
| Avg. Solve Time | Average prompt-to-correct-answer milliseconds for solved words only. Display seconds to one decimal place. Show **—** for zero solves, missing timing or disagreement about graded answers. This local feedback metric is separate from server effort per sprint second. |

The review list does not write to Track A. Study Deck controls are hidden. Example sentences, broader language review and any future integration need separate decisions.

### 6.2 Deployment acceptance

[Deployment](arena-deployment.md) is current. Verify the hosted V2 selection, authentication, scoring and recovery before Stage 5. Record hosted results against their deployed revision separately from [local regression](arena-acceptance.md#local-regression).

## 7. Build Ladder

Exactly one stage is `current`.

| Stage | Scope | Status |
| --- | --- | --- |
| 1 | Engine core, client-only (§3) | **done** |
| 2 | Sprint loop UI, client-only (§4) | **done** |
| 3 | Words & balanced batches, backend (§5) | **done** · [acceptance](arena-acceptance.md#stage-3) |
| 4 | Sessions and submission (§6) | done locally · [evidence](arena-acceptance.md#stage-4) |
| 4.5 | Vocabulary and UI refinement (§6.1) | done locally · [evidence](arena-acceptance.md#stage-45) |
| Deployment | Cross-site verification on real Neon (§6.2) | **current** · [checklist](arena-deployment.md#deployment-checklist) |
| 5 | Leaderboard: Ranked `60s Standard` (Text), best run per user, input-method filter, soft email gate, ceiling enforced | blocked · deployment acceptance and decisions #27, #34 and #35 |
| 6 | Japanese | queued |
| 7 | OS-keyboard path and per-run `input_method` | queued |
| 8 | Image modality | queued |
| 9 | Audio modality | queued |
| 10 | Zen + Gauntlet | queued |
| 11 | Unranked customizer, Script Drill | queued |
| 12 | More languages as data | queued |

Open questions per stage are in [proposal §14.3](../Proposal/reflex_arena.md#143-open); each is answered when its stage becomes `next`.

## 8. Timeline

Planning estimates in focused working days. No measured durations are available for the completed stages.

| Stage | Days | Depends on |
|---|---|---|
| 4 | 5–7 | Shared user export and test approval |
| 4.5 | Completed locally on 30 December 2026 | Local Stage 4 acceptance |
| Deployment | TBD | Stage 4.5 and an approved Neon test environment |
| 5 | 4–6 | Deployment acceptance and leaderboard decisions |

Size Stage 6 and later when each becomes next.

## 9. Relation to Other Docs

- **Track A (the other lane):** the ladders meet at this ladder's Stage 3 (the shared Spanish seed, accepted for TA-2) and later at TA-7, which needs Stage 2 — see [`../Proposal/track-a-v1/track_a_v1.md`](../Proposal/track-a-v1/track_a_v1.md) §8.
- **Identity and Auth** provide `active_account` for Arena. Ranked checks `is_verified` at start. Track A retains the verified `current_user` dependency.
- **Track A positions:** the Arena's position on each cross-track flow is in [proposal §15](../Proposal/reflex_arena.md#15-track-a-interlocks); both owners must sign off.

## 10. Baseline (Axiom 6)

The pre-Stage 4 baseline at `d1178d9` and subsequent results are in the [acceptance record](arena-acceptance.md). Before each new milestone, verify the current revision and run the [test procedure](../../Source-code/Tests/README.md).
