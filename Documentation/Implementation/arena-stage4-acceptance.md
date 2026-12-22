# Reflex Arena Stage 4 local acceptance

**21 December 2026 · Spanish Text · Open pool V1**

Stage 4 passed local verification. Stage 4.5 is current. The project owner moved the deployed portion of acceptance to a separate milestone after quality improvements. Stage 5 remains blocked until that milestone passes. See [decision #60](../Proposal/reflex_arena.md) and the [implementation index](README.md).

## Question and result

Does a browser sprint agree with independent server scoring, do invalid logs leave no saved run, and can retries produce exactly one stored result?

**Yes in the tested local cases.** The deployed answer is still unknown. The implementation was prepared against `d1178d9` and committed locally as `cae0b34`. The counts below describe the isolated implementation tests, not a CI run on the commit.

## Evidence

| Check | Observed result |
|---|---|
| Backend | 199 tests passed on PostgreSQL 16.2, including all 12 scoring vectors, time boundaries, invalid log rejection, ownership, replay and independent concurrent transactions. |
| Frontend | 459 tests passed in 25 files. TypeScript and Vite passed. The isolated archive lacked Git history for contributor generation, so the full npm build was not verified there. |
| Migration | Single head `7e19b27dc401`. Downgrade to `d41f7a9c2b10`, upgrade and Alembic check passed on disposable data. The local development database was also observed at the new head. |
| Browser automation | A 30-second Chromium sprint across two local origins registered and signed in a test user, solved an accented answer and skipped a word. The server and UI agreed. This used 301 synthetic entries. |
| Accepted Spanish pool | The candidate digest and manifest matched the [Stage 3 record](arena-stage3-acceptance.md). All 2,000 frozen entries matched. The updated sampler passed 100,000 simulated first batches with seed 20261220. |
| Sampling gates | Each ID must occur 1,350–1,650 times and at least 95% of batch effort totals must fall within 10% of the mean. These checks measure sampling, not translation quality. |

## Manual playtesting

The owner reported passing Unranked and Ranked gameplay, email gating, Spanish keyboard input, skip and quit controls, hidden-tab invalidation and results. The supplied 120 skipped entries had 120 distinct canonical spellings.

The owner also reported five successful network checks. Starting offline showed retries, buffered words stayed playable offline, exhaustion showed reconnection, an offline finish retained the submission, and reconnecting within the deadline saved the result. Successful replay and duplicate prevention were verified by automation. The owner did not manually replay a saved request.

## Stage 4.5 review

The sample contained both `comida` and `alimento` for “food” with the same accepted answers. Canonical spelling uniqueness alone permits that repetition. The pool scan identified 20 groups sharing a gloss, part of speech and hint, and 59 entries with semicolons. Review these as candidates, not confirmed errors.

Review regional or ambiguous prompts such as `ruta`, `seguro` and `estilar`. Check whether learners can identify Ranked mode, read the duration controls and interpret 100% accuracy with no solved words. Keep the scoring contract and frozen history intact during review.

## Deployment checklist

The project owner handles deployment after Stage 4.5. No Neon project or deployed application was reported at local acceptance. Record the deployed revision, pool version, environment, date and results without credentials.

- [ ] Provision a dedicated Neon test branch. Verify migrations over a direct connection and verify runtime pooling, asyncpg compatibility and reconnection after idle time.
- [ ] Import the approved snapshot and verify that the running application selects that version. Confirm shared Identity and Track A behaviour.
- [ ] Deploy the frontend and API on separate sites. Verify allowed origins, sign-in, session refresh and the Ranked email gate.
- [ ] Run the [cross-site browser test](../../Source-code/Tests/README.md) on the deployed setup and compare the browser score, server response and stored run.
- [ ] Confirm invalid timing, ownership, order, unissued IDs and excess reaction time create no run. Confirm a wrong answer counts as a mismatch within an otherwise valid log.
- [ ] Exercise lost acknowledgements and concurrent retries. Verify a stable batch per index, one run per session and owner-only replay after the deadline.
- [ ] Record evidence and resolve failures before unblocking Stage 5. Leaderboard policy decisions remain separate.
