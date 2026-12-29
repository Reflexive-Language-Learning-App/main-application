# Stage 4.5E.3 — Spanish Arena V2

The question for this release is whether newly started Ranked and Unranked sessions can use the accepted C.3 selection while preserving prior sessions, study topics and schedules. The local rehearsal passed. Nothing here seeds hosted databases.

## Release boundaries

- This incremental patch assumes main 4fc3a5a plus 4.5D, E.1 and the Ranked skip patch. No new Alembic revision. Stage C.3 data and acceptance files remain external.
- Apply the backend patch and restart all workers to use the new selector. An unpatched server still selects V1 even when the database contains V2. A patched server without the approved V2 selects V1.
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

The pinned report covers two 100,000-batch trials and 100 sessions of eight batches. Both trials passed with no exposure failures and 99.957% of effort totals within tolerance. The local database rehearsal additionally exercised ten batches for each mode, retry consistency, submission replay, V1 fallback, unchanged learning data and repeat import. These are backend checks. Browser verification, hosted deployment, cross-site recovery and deferred fluent review remain open. No board or speed rule was added.
