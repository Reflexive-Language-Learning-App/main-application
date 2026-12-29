# Stage 4.5E.1 — Optional Track A learning expansion

Base 4fc3a5a plus the Stage 4.5D patch. This supersedes the general-only proposal in CONTENT_D.md for the 84 additions. The original C archive remains required. No schema change or Arena publication is part of this step.

## What was verified

Can Track A gain 84 cards without losing any original topic IDs or changing timed membership? Yes in the in-memory projection. The original V1 candidate and both pinned manifests produced 2,248 stored identities including history, 2,084 active learning identities and 469 topic senses across 58 populated topics. The 401 original topic senses keep their order. The additional six C.3 identities for changed meanings remain outside Track A, so the combined future 2,254 figure does not apply to this import.

- All 84 enter Most common words, subject to placement and prior study. Existing ranks remain intact. The 84 appended ranks are 2,125 through 2,208, separate from source frequency scores.
- 68 senses have 87 memberships across 38 topic keys. 50 have one assignment, 17 have two and one has three. Personality and Giving instructions now have cards. The remaining 16 await appropriate topics. Topic assignments are curated per sense, never guessed from a spelling. New releases require their own mapping review.
- Content supplies the extended catalogue. Immersion filters it to active IDs. The original C-only pilot uses the original membership. Multiple memberships share one progress identity. No review schedule, existing lesson card, Arena member or pool is edited.
- 12 targeted tests passed in a scratch checkout. These include original importer checks, reconciliation, topic projection, synthetic lesson inventory and import validation. No live PostgreSQL writes, browser test or competitive acceptance run was performed.

## CMD workflow

Apply Stage 4.5D first if missing. From the repository root check and apply the new patch once.

~~~cmd
git apply --check "%USERPROFILE%\Downloads\Stage-4.5E.1.patch"
git apply "%USERPROFILE%\Downloads\Stage-4.5E.1.patch"
cd Source-code\Backend
call .venv\Scripts\activate
set "C=%USERPROFILE%\Downloads\Stage-4.5C-Review.zip"
set "C3=%USERPROFILE%\Downloads\Stage-4.5C.3-Review.zip"
python -B -m pytest -q --noconftest -p no:cacheprovider ../Tests/Backend/test_ta35_import.py ../Tests/Backend/test_spanish_reconciliation.py ../Tests/Backend/test_learning_refills.py
python -m extra_content.ta35 "%C%" --refills "%C3%"
~~~

Adjust both paths to the original ZIPs. The last command previews the configured local development database. It requires an already applied C pilot. If the database contains original V1 only, first follow TA35.md for the original C pilot. Do not replace its archive with C.3. If the preview reports inconsistent membership, stop and identify the database state. Do not delete data or change pinned digests.

## Applying the optional import

Only after verifying the preview and selected database, backing it up, stopping app workers and closing exercises, use the following commands in the same CMD window. Leave the normal automated test database unseeded. Prefer rehearsing on a local clone first.

~~~cmd
python -m extra_content.ta35 "%C%" --refills "%C3%" --apply
python -m extra_content.ta35 "%C%" --refills "%C3%"
~~~

Expect “already applied” on the second check. Always include --refills on subsequent verification of this expanded pilot. The old C-only command deliberately rejects the expanded membership. A partial or modified extension is rejected. Rollback requires the matching pre-extension backup and matching code. Never delete individual rows to roll back a card that may have learner history.

After restart, verify 2,084 eligible cards on an unplaced account, original lesson resume, nube in both sky and weather, ensayo across school, studying and literature, and eterno in general study. Completing a shared card should update all memberships once. Check existing due cards and old Arena sessions.

## Remaining work

This optional importer does not enable hosted release or a new Arena version. Arena still starts version 1. The planned C.3 pool remains exactly 2,000 cards. Complete the blocked acceptance checks before activation. Coordinate the six separate meanings and the 189 presentation differences before changing shared grading. Future integration must recognize this 2,248-row state, protect existing pilot data, preserve frozen sessions and avoid exposing Arena-only cards to learning. This step requires no database action to review the mapping.

## Follow-up

See [Arena V2](ARENA_V2.md) for the subsequent timed release. The two-archive Track A check remains valid after all six marked Arena-only identities are present.
