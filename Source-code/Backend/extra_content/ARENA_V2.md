# Stage 4.5E.3 — Spanish Arena V2

[Local setup order](CONTENT_PIPELINE.md) · [Release evidence](../../../Documentation/Implementation/arena-acceptance.md#stage-45) · [Hosted checks](../../../Documentation/Implementation/arena-deployment.md)

The question for this release is whether newly started Ranked and Unranked sessions can use the accepted C.3 selection while preserving prior sessions, study topics and schedules. The local rehearsal passed. Nothing here seeds hosted databases.

## Release boundaries

- The current checkout contains the V2 selector. Data archives and acceptance files remain external. Pool activation adds no schema migration.
- Use a consistent application revision across workers. Without an approved V2 manifest or with the V1 override, new starts can select V1. Check the selected version explicitly.
- The release verifies the exact C.3 identity file, acceptance summary, snapshot and existing Track A data. It requires the original Spanish V1 and the complete 2,084-card Track A extension. A different release needs new review and pins.
- Content retains 2,248 existing rows and receives six marked Arena-only identities. They are excluded from general learning, topics and review. The 1,994 shared identities keep their existing Content data. C.3 timed prompts, hints and accepted answers belong to the frozen Arena members. The original C pilot alone is insufficient for this importer.
- Sessions retain their issued pool ID for retries, refills and grading. Starts still replace another live sprint for the same account under Stage 4 rules. V2 batches exclude equivalent prompts by normalized cue, POS and hint, plus canonical spellings. A repeated batch index returns the original ordered IDs. The server uses frozen accepted answers for grading. Skip costs use minimum accepted effort. Solved-word credit follows actual input.
- Do not silently combine scores across competitive versions in Stage 5. Stage 5 speed enforcement and leaderboard policy remain separate.

## Local CMD

From Source-code\Backend with the virtual environment active, set the three paths to the original, unedited archives. This is the repeatable procedure for another development database. Do not repeat the import if verification says already installed.

~~~cmd
set "C=%USERPROFILE%\Downloads\Stage-4.5C-Review.zip"
set "C3=%USERPROFILE%\Downloads\Stage-4.5C.3-Review.zip"
set "REPORT=%USERPROFILE%\Downloads\Stage-4.5C.3-Acceptance.zip"
python -m extra_content.arena_v2 "%C%" "%C3%" "%REPORT%"
~~~

For a fresh local installation follow ARENA_STAGE3.md, TA35.md and LEARNING_REFILLS.md first. Verify the target database, back it up and stop application workers before applying. Leave the automated test database unseeded.

~~~cmd
python -m extra_content.arena_v2 "%C%" "%C3%" "%REPORT%" --apply
python -m extra_content.arena_v2 "%C%" "%C3%" "%REPORT%"
~~~

Verify new sessions on the patched backend using the query below. The latest pre-upgrade runs can legitimately report version 1. An idle application has no new sessions.

~~~sql
SELECT pool_version, mode, status, started_at
FROM sprint_sessions WHERE language_code = 'es'
ORDER BY started_at DESC LIMIT 5;
~~~

## Rollback and evidence

Set ARENA_FORCE_V1=true in the backend worker environment and restart every worker to send new starts to V1. V1 contains 19 cards flagged by the newer screening policy. Prefer pausing public play if sensitive content must stay unavailable. Remove the override and restart to resume V2. Keep both frozen pools and all progress. Full backup restoration is a separate destructive operation that can lose later activity.

Local C.3 sampling, import, rollback selection and an authenticated V2 Chromium sprint passed. See the [acceptance record](../../../Documentation/Implementation/arena-acceptance.md) for the scope and remaining editorial work. Hosted recovery, Neon checks, boards and speed enforcement remain open.
