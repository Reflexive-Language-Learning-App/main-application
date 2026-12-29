# Stage 4.5D — Spanish integration readiness

Base 4fc3a5a, 29 December 2026. Offline proposal only. The C.3 code is already merged. Do not apply the old C patches again. See CONTENT_C3.md for previous findings and TA35.md for the optional local Track A pilot.

## Question and result

Can the two pinned catalogues support exactly 2,000 timed entries and a larger learning selection while retaining every existing topic reference? Yes at the manifest level. The versioned database import, learning schedules, live API, scoring and acceptance are still unverified for this proposal.

| Selection | Count | Policy |
|---|---:|---|
| Existing curated Track A | 2,000 | Keep original C identities, placement and lesson metadata |
| Proposed general learning additions | 84 | Include new C.3 families in general learning only. No automatic topic assignments |
| Proposed Track A | 2,084 | All 401 current topic senses retained across 56 populated topics |
| Proposed Arena | 2,000 | Exactly the original C.3 membership and presentation |
| Shared after expansion | 1,994 | 1,910 existing plus 84 new |
| Learning only | 90 | 84 timed exclusions and six earlier readings |
| Arena only | 6 | Separate proposed meanings, pending Track A decisions |
| Distinct proposed active identities | 2,090 | Count the union once |
| Including historical V1 | 2,254 | Projected stored identities if both releases coexist |

The 13 topic senses excluded from timed play span 11 topics. They stay eligible for learning. Keep existing topic order and empty placeholders. The dynamic common list is calculated by Track A at runtime, subject to placement and prior progress. The ID lists in the report describe membership only.

Preserve both representations for the 189 shared IDs with different cues, hints or accepted answers. Of these, 91 have different answer sets. Reconcile grading where lessons and timed prompts genuinely ask for the same sense. Keep deliberate target-specific exercises separate. The six new meanings are importar, cámara, mal, mayor, reducir and periodo. Never remap schedules by spelling. The proposed conservative first release keeps existing C readings for Track A, including older wording still needing review.

## Reproduce in CMD

From Source-code\Backend in the activated environment, use original review archives. Adjust their locations as needed. The module opens no database session, makes no changes to either archive and refuses an existing output file.

~~~cmd
set "C=%USERPROFILE%\Downloads\Stage-4.5C-Review.zip"
set "C3=%USERPROFILE%\Downloads\Stage-4.5C.3-Review.zip"
python -m extra_content.reconcile_spanish "%C%" "%C3%" "%TEMP%\spanish-plan.json"
python -B -m pytest -q --noconftest -p no:cacheprovider ../Tests/Backend/test_ta35_import.py ../Tests/Backend/test_spanish_reconciliation.py
~~~

Both existing TA-3.5 importer tests and six synthetic reconciliation tests passed on the baseline plus these new files. The real manifest projection also succeeded. The review ZIP includes the generated plan and convenience CSVs. Keep the reports internal and preserve the original source archives and credits. These files are unsuitable as import commands or learner-facing content.

## Integration sequence after this checkpoint

1. Leave the current production paths unchanged until rollout. Confirm whether a target database contains only V1 or also has the optional TA-3.5 pilot. Never substitute C.3 in the C-only importer. The pilot currently enforces exact database membership. Resolve that before adding any shared rows. Back up before database work. Use the dedicated test database first.
2. Keep vocabulary writes behind Content's public interface. Validate stable IDs, meaning and provenance. The existing ensure_words rejects differing glosses, including editorial changes. Resolve reviewed differences explicitly without weakening that check globally. Avoid overwriting V1 glosses, source.lesson_card, ta35 flags or existing placement ranks. Append new learning ranks separately from Arena rank. Ensure Arena-only additions stay out of fallback learning and review when the pilot is absent.
3. Immersion owns lesson state, placement, progress and retry receipts. Preserve unfinished cards, topic keys and FSRS history. Exercise old and new accounts, overlapping topics, due-only review, held senses, import twice and rollback. Track A release migration a35f20261228 is independent of this report. Do not seed the automated test database for normal fixture-based tests.
4. Arena owns snapshots and scoring. Use a new frozen pool. Current sessions start on version 1. Change the selector for new sessions only after approval. Keep existing pool IDs for issued sessions and recovery. Live exclusion currently covers canonical spellings. Equivalent-task exclusion in the offline preview still needs live integration and checks.
5. Acceptance remains blocked by the prior Visual Studio telemetry alert. Resolve the emitter before testing the pinned C.3 digest. Both 100,000-batch gates and the 100-session preview remain pending. No result here authorizes activation. Revisit UI, offline retries, deployment on Neon and cross-site checks before Stage 5. Fluent review remains deferred.

Maintain the modular monolith. Use public module interfaces, keep Identity and separate transaction locks intact, and preserve shared keyboard behaviour. Follow AGENTS.md and project axioms. Work via incremental patches without commits or pushes. Test approval here covers topic preservation, learning eligibility and pool separation.
