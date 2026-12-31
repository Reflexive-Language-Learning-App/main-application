# Reflex Arena acceptance

**30 December 2026 · Spanish pilot · Local acceptance through Stage 4.5**

[Implementation](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) · [Test commands](../../Source-code/Tests/README.md) · [Hosted checks](arena-deployment.md)

The local V2 sprint passed. Hosted acceptance remains open. Keep historical results tied to their own revision and pool. Counts from different runs overlap.

## Stage 4.5

Can the revised timed pool retain balanced exposure, preserve learning progress and produce the same result in the browser and database? The Spanish pilot passed these checks. The acceptance report still marks editorial review as required. The statistical trials and import rehearsal predate the UI regression run.

### Vocabulary and identity

Of 117 decisions, 40 corrected cues, 60 excluded entries, 12 held entries for investigation and five retained existing wording. Seven further exclusions brought the withheld total to 79. Another 84 cards revealed their answers in timed play (71 literal and 13 accent-only matches). They remain available to learners. Screened replacements kept the timed pool at 2,000.

| Selection | Verified state |
|---|---|
| Track A | 2,084 active cards. All 401 original topic senses retained. Of 84 additions, 68 contribute 87 memberships and 16 are general-only. Total 469 senses across 58 populated topics. |
| Arena | 2,000 V2 members and 1,928 distinct cue/POS/hint combinations. V1 retains its 2,000 frozen members. |
| Shared Content | 1,994 shared, 90 learning-only and six Arena-only identities. The union is 2,090 active identities. Including 164 historical rows gives 2,254 stored rows. |
| Preservation | Pre-import comparison matched 48 progress records, 82 review logs, 12 V1 runs and 17 V1 sessions. These counts describe that checkpoint only. |

The rehearsal covered ten batches per mode, repeated batch requests, submission replay, repeat import and selection rollback. The owner checked Track A manually. A separate Ranked run recorded 122 skips from 150 issued cards across five batches with no repeated spelling or equivalent prompt.

### Sampling

Each trial used seed `20261220` and 100,000 batches of 30. Every ID had to appear 1,350–1,650 times. At least 95% of effort totals had to lie within 10% of the trial mean.

| Trial | Appearances per ID | Effort in range | Exposure failures |
|---|---:|---:|---:|
| Standard | 1,377–1,626 | 99.957% | 0 |
| Equivalent prompts grouped | 1,375–1,636 | 99.957% | 0 |

The grouped trial required 1,633 redraws. The preview completed 100 sessions of eight batches without repeated canonical spellings or equivalent prompts. The earlier telemetry interruption was resolved before these trials. Screening found no active policy flags. Fluent review of the 84 replacements, ambiguous and regional cues and the 100 controls remains deferred.

### Release pins

Keep the original archives, credits and licences outside the checkout. These SHA-256 values identify the named members or the canonical snapshot. See [reproduction](../../Source-code/Backend/extra_content/CONTENT_PIPELINE.md) and [V2 verification](../../Source-code/Backend/extra_content/ARENA_V2.md).

| Input | SHA-256 |
|---|---|
| Original C · identity.json | `2969bf90e867cdf5e1766feaa2e4b20438fe7ee5aba80e8bf0d3dc26a0eabd58` |
| C.3 · identity.json | `04a5e7e9a8479612547c679a3037157f291c718e2c33a532ac2c1ead161ed596` |
| C.3 acceptance · summary.json | `78083d802d10714a72c848aceb5a71ce332e1d56fba0dba4c3d446762b3b64c2` |
| V2 frozen snapshot | `dd423ac12698c22af21168798a58d9fd6bbfa3886881b11ca163da8bad48a2e0` |

## Local regression

**Revision `3072778` · 30 December 2026 · Local runs, no CI claim**

| Check | Evidence |
|---|---|
| Backend | 286 passed on the isolated test database. Two initial SMTP setup errors cleared with native Windows OpenSSL. One Starlette test-client deprecation warning remained. |
| Frontend | 487 passed with a clean lockfile install on Node 25.8.1. On Node 22.24.0, 443 passed first, then all 44 in two files passed separately after worker startup timeouts. Type checking, production builds and PWA checks passed. Use Node 22 for CI parity. |
| Interface | The owner reviewed the redesigned lobby and results. Tests covered the three keyboard groups, filters, zero-effort dash and unpenalised last word. Solves of 1.2s and 2.8s averaged 2.0s despite a 4s skip and an unfinished prompt. |
| Chromium layout | 34 applicable desktop and mobile cases passed on rerun. 24 device-inapplicable cases skipped. Coverage included Track A navigation, interrupted lessons and Spanish input. The first runner stalled during teardown. |
| Database | Development and test schemas matched head `a35f20261228`. A disposable database migrated from empty to that head and received catalogue and pool data only before browser testing. New starts selected V2. |
| Authenticated browser | Across two local HTTPS origins, Chromium registered and signed in a test account, solved one word and skipped one in a 30s Unranked V2 sprint. Browser, response and stored score agreed at 3 with zero mismatches. The disposable database was removed. |
| Stored results | Rechecked seven existing V2 runs (one Ranked and six Unranked). Across 420 issued prompts, 219 skips and five solves including two accented answers, no order or score discrepancies or within-session repeats of ID or canonical spelling were found. No alternate spelling was typed in this sample. |

Ranked skip costs, alternative answers, replay, recovery and account isolation have automated coverage. The latest browser sprint did not repeat live Ranked or offline scenarios. This local run provides no hosted Neon, Firefox or WebKit evidence. The [deployment checklist](arena-deployment.md#deployment-checklist) remains open.

## Stage 3

**Done · 21 December 2026.** The project owner accepted the reviewed Spanish pool for V1 after the top-100 review and separate 50-word sample. The Track A lead approved the shared schema. Revisit content issues during V1 playtesting. Acceptance covers offline generation and backend import. The client used fixtures at this stage.

[Implementation ladder](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) · [Import guide](../../Source-code/Backend/extra_content/ARENA_STAGE3.md) · [Data licence](../../DATA_LICENSE.md) · [Credits](../../THIRD_PARTY_NOTICES.md)

### Acceptance evidence

The same reviewed input produced stable IDs and a balanced pilot pool. Two imports into one fresh PostgreSQL 16 database left 2,000 distinct vocabulary IDs, one pool and 2,000 memberships. The separate importer leaves the generator's `applied: false` dry-run flag unchanged.

| Check | Result |
|---|---|
| Backend tests | 108 passed, including 9 quality regressions |
| Latest frontend baseline | 449 passed in 23 files |
| Independent 30-word batches | 100,000 at seed 20261220 |
| Word appearances | 1,394–1,630, within 1,350–1,650 for every ID |
| Total effort | Mean 212.21852, with 99.92% within ±10% (minimum 95%) |
| Review | 243 corrections including 60 exclusions, zero unresolved collisions or unused overrides |
| Distribution | 989 nouns, 599 verbs, 325 adjectives, 87 adverbs |

The seed pipeline excluded 108 ambiguous function-word forms from frequency aggregation. The accepted pool keeps 71 identical English and Spanish prompts for playtesting. Fourteen of the first 20 words are verbs. Track A may try the soft mix in the ladder for new words only. Do not reorder scheduled reviews.

### Import identity

Spanish `es`, pool version 1, pipeline 2, wordfreq 3.1.1 large, Kaikki snapshot label 2026-12-20. Digest values below use the generator’s SHA-256 conventions. Use the **candidate** value for the importer. The review token belongs only to the seed command.

| Item | SHA-256 |
|---|---|
| Candidate | `87b2a5b04d465894f63e94e1768b8d49e00cd4a12ca364ff3fb94dbf7fb5ff89` |
| Review | `ad9f0856f859eee3916fc4ebc6e09cbf874ec89f39ed260f92e67c4f827eafc9` |
| Kaikki JSONL bytes | `336903d1290968d77bd361c620d7d799ad7a7a9bc6ad353ec35954f2e15fbe6f` |
| Corrections | `1ec6d563a0c0e37cea5782248e7923726f84828fe767ecca9b80912331dacd79` |
| Membership | `747cf01e1b09ef6a34a8c0b3b2406554a5ba8010ac2f7a0e75d9499d5aae1a0b` |
| Frozen prompts and grading | `e4fea97d57a6f9fb408fb7fcfc6c0a0847cf0abd3adb64165be3ee70c960fc4d` |

Keep any earlier experimental V1 database separate. Never overwrite an existing frozen pool. A changed published pool requires a new version and board.

### Historical handoff

- **TA-2.** After TA-1 and branch integration, use revision `a30e5c01ab12` and `from app.modules.content import make_word_id`. Check the actual head before creating a migration. Progress references `vocabulary.id`. Use fixtures for isolated tests or the accepted snapshot for integration.
- **Stage 4.** Stage 4 adds the active-only Identity export and approved tests. Use frozen member prompts and grading. Prevent duplicate canonical spellings across issued batches while preserving separate senses. Stage 3 originally tested UUID uniqueness only.
- **V1 playtest.** Check repeated spellings such as *mejor*, cognate difficulty, ambiguous clues, hints and the initial learning mix. Log the word ID and pool version for each finding. Complete public attribution and licence review before launch.

## Stage 4

The pre-Stage 4 baseline at `d1178d9` was 177 backend and 451 frontend passes.

**21 December 2026 · Spanish Text · Open pool V1**

### Question and result

Does a browser sprint agree with independent server scoring, do invalid logs leave no saved run, and can retries produce exactly one stored result?

**Yes in the tested local cases.** See [hosted results](arena-deployment.md#deployment-checklist) for later staging evidence. The implementation was prepared against `d1178d9` and committed locally as `cae0b34`. The counts below describe the isolated implementation tests, not a CI run on the commit.

### Evidence

| Check | Observed result |
|---|---|
| Backend | 199 tests passed on PostgreSQL 16.2, including all 12 scoring vectors, time boundaries, invalid log rejection, ownership, replay and independent concurrent transactions. |
| Frontend | 459 tests passed in 25 files. TypeScript and Vite passed. The isolated archive lacked Git history for contributor generation, so the full npm build was not verified there. |
| Migration | Single head `7e19b27dc401`. Downgrade to `d41f7a9c2b10`, upgrade and Alembic check passed on disposable data. The local development database was also observed at the new head. |
| Browser automation | A 30-second Chromium sprint across two local origins registered and signed in a test user, solved an accented answer and skipped a word. The server and UI agreed. This used 301 synthetic entries. |
| Accepted Spanish pool | The candidate digest and manifest matched the [Stage 3 record](#stage-3). All 2,000 frozen entries matched. The updated sampler passed 100,000 simulated first batches with seed 20261220. |
| Sampling gates | Each ID must occur 1,350–1,650 times and at least 95% of batch effort totals must fall within 10% of the mean. These checks measure sampling, not translation quality. |

### Manual playtesting

The owner reported passing Unranked and Ranked gameplay, email gating, Spanish keyboard input, skip and quit controls, hidden-tab invalidation and results. The supplied 120 skipped entries had 120 distinct canonical spellings.

The owner also reported five successful network checks. Starting offline showed retries, buffered words stayed playable offline, exhaustion showed reconnection, an offline finish retained the submission, and reconnecting within the deadline saved the result. Successful replay and duplicate prevention were verified by automation. The owner did not manually replay a saved request.

### Review findings

The sample contained both `comida` and `alimento` for “food” with the same accepted answers. Canonical spelling uniqueness alone permits that repetition. The pool scan identified 20 groups sharing a gloss, part of speech and hint, and 59 entries with semicolons. Review these as candidates, not confirmed errors.

The Stage 4 review also flagged `ruta`, `seguro`, `estilar`, mode visibility and the zero-solve display. See [Stage 4.5](#stage-45) for the implemented changes and remaining editorial work.
