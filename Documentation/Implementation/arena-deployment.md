# Reflex Arena deployment

**Current milestone · Private staging live on the tested baseline · Acceptance open · Owner Inndhar**

Can a learner finish a V2 sprint across sites, recover from interruptions and get exactly one correct stored result? **Yes for the sampled sessions on 31 December 2026.** Account isolation, hosted rejection checks and the release after PR #57 remain open. Keep Stage 5 blocked.

[Implementation](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) · [Backend](../../Source-code/Backend/README.md) · [Frontend](../../Source-code/Frontend/README.md) · [Tests](../../Source-code/Tests/README.md)

## Release boundary

| Component | Tested on 31 December 2026 | After PR #57 |
|---|---|---|
| Vercel frontend | `038467f` · Vite in `Source-code/Frontend` · `npm ci`, `npm run build`, output `dist` | Confirm which commit the stable domain serves |
| Render API | Release baseline `13addd8` · Python in `Source-code/Backend` · `/health` returned 200 | Check deployed revision separately from Vercel |
| Neon staging | `a35f20261228` · 13 application tables plus Alembic · V2 sessions persisted | `ee95cf6` expects `a42026123101` and a nullable JSON column |

A merge does not establish the live versions. The [TA-4 Food and drink pilot](../Proposal/track-a-v1/ta-4.md) adds sentence practice to the topic flow. The [migration](../../Source-code/Backend/alembic/versions/a42026123101_sentence_practice.py) changes an existing table, so counting tables cannot verify this upgrade.

### Check staging before rollout

Select the staging branch and application database in Neon. Run these read-only queries before and after the release.

```sql
SELECT version_num FROM alembic_version;

SELECT table_schema, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name = 'user_language_state'
  AND column_name = 'sentence_practice';
```

- **Old baseline** — `a35f20261228` and no column. Schedule the migration before starting the new API.
- **PR #57 schema** — `a42026123101` and one row with `public`, `json`, `YES`. Check the deployed revisions and proceed to smoke checks.
- **Other result** — stop and reconcile the branch, schema and release history. Never change the Alembic stamp to force a match.

Confirm a restorable backup and pause workers before migrating. Use the [backend release procedure](../../Source-code/Backend/README.md#track-a-release) once with a verified direct connection to staging. Confirm the release job supports the connection format and TLS. The pooled Render runtime converts its URL separately. The original empty-database helper is pinned to the previous head. No vocabulary reload is needed.

Verify the column, then deploy the API and matching frontend in that order. If the frontend advanced first, keep the pilot paused until both match. Check health, sign-in, existing Family progress and the Food topic. Confirm an ineligible learner sees the prerequisites. With eligible vocabulary, open Jumbler and Cloze and check that practice resumes after signing back in. Repeat a V2 sprint and compare the UI, API and saved row. Record both commits, schema, browser and UTC time. If compatibility fails, return to the previous application pair and retain the additive column. Downgrading drops sentence state.

### Pilot settings

Keep the stable HTTPS API origin in Vercel’s `VITE_API_BASE_URL`. On Render set `FRONTEND_URL` to the stable frontend origin and `CORS_ALLOWED_ORIGINS` to a JSON array containing that exact origin. Keep the pooled `DATABASE_URL`, signing secret and Resend key on the backend. Use `ENVIRONMENT=production`, `EMAIL_PROVIDER=resend` and `ARENA_FORCE_V1=false` for the private pilot. Start with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

The pilot uses the Resend test sender with the account owner’s inbox. Plan a verified sender domain for other recipients. Keep verification enabled. Use a separate test database for automated fixtures. Preserve the [release pins](arena-acceptance.md#release-pins), attribution and private archive restrictions. Keep the [local importers](../../Source-code/Backend/extra_content/ARENA_V2.md) restricted to localhost.

## Deployment checklist

### Hosted evidence · 31 December 2026

The owner compared browser results with Neon. The five latest submitted V2 sessions in the final sample each had one saved run and zero mismatches. Times below are UTC session starts. Browser checks used Chromium where automated.

| Start | Scenario | Observed result |
|---|---|---|
| 09:17 and 09:19 | Ranked and Unranked | Scores 23 and 24 matched storage, four solves each |
| 10:07 | Offline finish and reconnect | 18 points, 26 solved units, 12 deleted, 68.42% accuracy |
| 15:03 | [Cross-site browser test](../../Source-code/Tests/README.md) | Registration and sign-in succeeded. UI, API and Neon agreed on 10 points for one solve and one skip |
| 15:19 | Offline start, buffer exhaustion and lost acknowledgement | Retry issued one sprint. Play resumed after 30 buffered words. Retrying the accepted save returned the same 9 points and one stored run |
| 15:37 | Two tabs and late owner replay | Requests overlapped for 572 ms. Both returned the same result. Replay 67 seconds later returned it again. One skip, zero points, one run |
| 15:45 | Concurrent refill | Two requests for index 1 overlapped for 759 ms and returned identical ordered data. 60 distinct IDs across two batches, 16 skips, zero points, one run |

Overlap was measured in the browser. Earlier samples showed no saved runs for expired or replaced sessions. Family retained 5/9 introduced after sign-in, with five progress rows, five reviews and one lesson. An unverified second account reached its own Arena lobby and received HTTP 403 on Track A. That check ended before pending-result ownership could be verified.

### Remaining checks

- [ ] Complete the PR #57 checks above. Verify the [release counts](#expected-results) and exclusions separately from the sprint sample.
- [ ] Verify session refresh and the Ranked gate with an unverified account. Compare independent progress for two verified learners on the same browser.
- [ ] Leave a pending result for A, sign in as B and confirm B cannot see or submit it. Return to A and confirm recovery with one stored run.
- [ ] Verify hosted rejection and mismatch handling with approved fixtures. Local session and V2 suites passed 27 checks before PR #57, including timing boundaries, order, repeated or unissued IDs, excess reaction time, wrong answers and non-owner replay. Keep [local evidence](arena-acceptance.md#local-regression) separate.
- [ ] Record the remaining scoring, display and interruption cases below. Resolve failures before sign-off.

## Expected results

- Confirm the approved 2,000-member V2 snapshot for both new modes. Existing sessions must retain their original pool. For this pilot verify 2,084 learning cards, 469 topic senses and no Arena-only cards in study. Check placement, resume and shared progress using test accounts.
- Confirm session continuity across sign-in, refresh and logout. Check the configured token and cookie paths, origin handling and account isolation. Unverified users may start Unranked. Ranked requires verification at start and a 60s duration.
- Check an accented answer, an alternate spelling, a Ranked skip, an all-skips result and a partially typed final word. Compare scores and skip counts across UI, API and storage. Check the zero-effort dash and average of solved prompt times separately. Do not treat these display values as scoring inputs.
- Start offline, interrupt mid-sprint, exhaust the buffer, finish offline and reconnect on either side of the save deadline. New saves are accepted from two seconds before the scheduled finish through 60 seconds afterwards. Local retention of 24 hours never extends this window. A saved run must replay for its owner without another insert.
- Capture each result with the environment, commit, date, pool, browser, expected and actual behaviour. Separate skipped cases from passes. Omit account details, tokens, logs containing credentials and data dumps.

## Recovery and release decision

If the pool or scoring is wrong, pause new play and preserve existing records. The [V2 rollback notes](../../Source-code/Backend/extra_content/ARENA_V2.md#rollback-and-evidence) describe a new-start override. V1 has 19 policy flags, so its availability does not establish public suitability. A database restore is a separate operation requiring approval and a verified backup.

Keep the pilot private while the checklist is open. A health check returned 502 once and later 200. A learner separately reported a temporary blank blue screen on startup. The cause is unconfirmed. Track visible loading and retry feedback as a follow-up.

Before Stage 5, decide whether corrections should affect the whole sprint or only the word being typed, and whether skipped or unfinished attempts should count toward accuracy. Keep comparisons separated by pool version. No scoring change was made during acceptance.
