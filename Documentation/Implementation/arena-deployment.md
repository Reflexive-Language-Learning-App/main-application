# Reflex Arena deployment

**Current milestone · Hosted acceptance pending · Owner Inndhar**

Can a signed-in learner finish a V2 sprint across the deployed sites, recover from interruptions and get exactly one correct stored result? [Local evidence](arena-acceptance.md#local-regression) establishes a baseline only. Keep Stage 5 blocked until the hosted checks pass. No hosted provider configuration or provisioning is implied by this document.

[Implementation](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) · [Backend](../../Source-code/Backend/README.md) · [Frontend](../../Source-code/Frontend/README.md) · [Tests](../../Source-code/Tests/README.md)

## Before deployment

1. Record the release commit, test environment, expected schema head and V2 [release pins](arena-acceptance.md#release-pins). Obtain owner approval for the hosting plan and data load. Check source attribution, data licences and public notices. Keep restricted review material private.
2. Use a dedicated Neon test branch and separate test accounts. Keep the automated fixture database empty of pilot data. Confirm a recoverable backup and rollback plan before writes. Keep credentials and signing secrets in the hosting environment.
3. Configure the frontend build with the HTTPS API origin in `VITE_API_BASE_URL`. Set `FRONTEND_URL` and the precise `CORS_ALLOWED_ORIGINS` allowlist on the backend. Check mail delivery configuration for email verification. Never put private values in frontend variables.
4. Confirm the migration connection is direct. The repository release step is `python migrate.py` from the backend before workers start. Verify the resulting Alembic head against the release. Check runtime pooling separately. Migrations create schema only.
5. Review a hosted data-loading procedure with the Content and Track A owners. The [local release guides](../../Source-code/Backend/extra_content/ARENA_V2.md) describe inputs and order. Their localhost protections must remain intact. No hosted importer has been accepted. Keep play paused until selection is verified.

## Deployment checklist

Record the deployed revision, pool version, environment, date and results without credentials.

- [ ] Provision a dedicated Neon test branch. Verify migrations over a direct connection and verify runtime pooling, asyncpg compatibility and reconnection after idle time.
- [ ] Import the approved snapshot and verify that the running application selects that version. Confirm shared Identity and Track A behaviour.
- [ ] Deploy the frontend and API on separate sites. Verify allowed origins, sign-in, session refresh and the Ranked email gate.
- [ ] Run the [cross-site browser test](../../Source-code/Tests/README.md) on the deployed setup and compare the browser score, server response and stored run.
- [ ] Confirm invalid timing, ownership, order, unissued IDs and excess reaction time create no run. Confirm a wrong answer counts as a mismatch within an otherwise valid log.
- [ ] Exercise lost acknowledgements and concurrent retries. Verify a stable batch per index, one run per session and owner-only replay after the deadline.
- [ ] Record evidence and resolve failures before unblocking Stage 5. Leaderboard policy decisions remain separate.

## Expected results

- Confirm the approved 2,000-member V2 snapshot for both new modes. Existing sessions must retain their original pool. For this pilot verify 2,084 learning cards, 469 topic senses and no Arena-only cards in study. Check placement, resume and shared progress using test accounts.
- Confirm session continuity across sign-in, refresh and logout. Check the configured token and cookie paths, origin handling and account isolation. Unverified users may start Unranked. Ranked requires verification at start and a 60s duration.
- Check an accented answer, an alternate spelling, a Ranked skip, an all-skips result and a partially typed final word. Compare scores and skip counts across UI, API and storage. Check the zero-effort dash and average of solved prompt times separately. Do not treat these display values as scoring inputs.
- Start offline, interrupt mid-sprint, exhaust the buffer, finish offline and reconnect on either side of the save deadline. New saves are accepted from two seconds before the scheduled finish through 60 seconds afterwards. Local retention of 24 hours never extends this window. A saved run must replay for its owner without another insert.
- Capture each result with the environment, commit, date, pool, browser, expected and actual behaviour. Separate skipped cases from passes. Omit account details, tokens, logs containing credentials and data dumps.

## Recovery and release decision

If the pool or scoring is wrong, pause new play and preserve existing records. The [V2 rollback notes](../../Source-code/Backend/extra_content/ARENA_V2.md#rollback-and-evidence) describe a new-start override. V1 has 19 policy flags, so its availability does not establish public suitability. A database restore is a separate operation requiring approval and a verified backup.

| Gate | Hosted result | Evidence |
|---|---|---|
| Schema, pooling and reconnect | Pending | — |
| Approved content and Track A continuity | Pending | — |
| Cross-site identity and email gate | Pending | — |
| Sprint scoring and validation | Pending | — |
| Recovery and concurrency | Pending | — |

Record failures and retest here. Public boards and speed enforcement remain Stage 5 decisions. Keep comparisons separated by pool version.
