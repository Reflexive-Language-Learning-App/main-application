# Spanish vocabulary pipeline

**December 2026 · Offline review and reproduction**

The Spanish pilot uses original C for Track A, the C.3 refills for learning and the approved C.3 snapshot for Arena V2. The review steps below explain how the inputs were made. To install existing archives locally, use the four setup guides in order.

| Step | Guide | Expected local result |
|---|---|---|
| 1 | [V1 seed](ARENA_STAGE3.md) | 2,000 vocabulary rows and frozen Arena V1 |
| 2 | [Original C pilot](TA35.md) | 2,164 stored rows and 2,000 eligible learning cards |
| 3 | [Learning refills](LEARNING_REFILLS.md) | 2,248 stored rows and 2,084 eligible learning cards |
| 4 | [Arena V2](ARENA_V2.md) | 2,254 stored rows, including six Arena-only meanings, and 2,000 frozen V2 members |

Check the installed state before running any importer. For an expanded pilot use the two-archive refill check and V2 preview. Do not reapply an earlier seed or use the C-only verifier on expanded membership. Keep the original V1 seed, C review, C.3 review and C.3 acceptance archives. See the [release pins](../../../Documentation/Implementation/arena-acceptance.md#release-pins), [data terms](../../../DATA_LICENSE.md) and [notices](../../../THIRD_PARTY_NOTICES.md).

## Reproducing the review

[Initial review](#pilot-and-b1) · [Ranking](#b2-ranking-and-blind-comparison) · [Screening](#b3-screening-and-refill) · [Identity](#c-identity-mapping) · [Timed release](#c3-timed-selection) · [Reconciliation](#d-reconciliation-and-e-integration)

Run from `Source-code/Backend` in Windows CMD with the seed environment activated. Use fresh destinations, the pinned dictionary and unmodified private review inputs. Stop on a failed check. Intermediate candidates and CSVs are internal evidence only. Keep their source references, notices and licences. The C.2 commands below are historical and can be skipped when producing C.3.

## Pilot and B.1

Audited weak senses and frequency contamination. The 117 decisions were 40 corrections, 60 exclusions, 12 investigations and 5 retained. Seven additional exclusions brought the input to 124 decisions. All 79 held identities remain out. The first review indexed 91,137 heads and proposed 35,522 catalogue entries. These are historical counts, not approved cards.

Review only. No database or network access is required. Run from Source-code\Backend with the existing seed environment (wordfreq 3.1.1). Keep inputs and outputs outside Git. Use new paths for each run. The public dictionary phase reads a large JSONL file and can take several minutes. Allow memory for the full index.

### CMD

Save the reviewed CSV to Downloads. Use the approved es-v1-corrected directory with candidate.json and corrections-v2.json intact. The first command checks the review without processing the dictionary.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "RULES=%USERPROFILE%\Downloads\spanish_vocab_decisions.csv"
set "OUT=%DATA%\pilot45"
python -m app.modules.content.spanish_review "%DATA%\es-v1-corrected" "%RULES%" "%OUT%\preflight"
python -I -B app\modules\content\spanish_index.py "%DATA%\kaikki.org-dictionary-Spanish.jsonl" "%OUT%\index.json"
python -m app.modules.content.spanish_review "%DATA%\es-v1-corrected" "%RULES%" "%OUT%\review" --index "%OUT%\index.json"
python -m app.modules.reflex_arena.spanish_pilot "%OUT%\review\catalogue.json" "%OUT%\arena"
~~~

Stop on any error. Use the index produced locally from the pinned source. A matching source hash in a manifest alone cannot authenticate an externally supplied index. Never pass these drafts to the Stage 3 importer.

### Interpreting outputs

- preflight/decisions.json records the 124 dispositions and the 40 proposed cues. These cues are curated for this specific CSV. Revisit CUES if editorial choices change. Retain leaves existing wording unchanged.
- index.json retains candidate meanings, raw qualifiers, tags, topics, example counts, source line and zero-based sense offsets, and inflection evidence. Look up full examples in the original source subject to reuse rights. Keep existing attribution and data notices with derivatives.
- A form with multiple plausible heads, another POS or name evidence contributes only to contested mass. Unique mass is measured relative to available dictionary links, not actual sense usage. Frequency units are 10^-12. Shared forms appear under each linked head for inspection. Never sum contested totals across heads. Review high-impact changes and expression-dependent forms manually.
- review/catalogue.json is an offline shortlist. Original IDs identify previous records only. The new target esforzarse, changes of sense, proposed new words and retained alternative senses still require identity review. No new UUIDs are published. One cue per candidate is proposed. The full dictionary index retains other meanings. Regional and topic labels remain unverified.
- arena/provisional2000.csv keeps 1,921 baseline comparators, including pending corrections, and refills 79 vacancies. arena/rerank2000.csv shows a separate full re-selection in conservative rank order. Compare these before adopting any membership changes. Rank is catalogue position, not a new learning order.
- pilot117.csv includes all original decisions including holds. controls100.csv samples unaffected V1 rows after refill by POS and four original frequency bands with seed 20261227. replacements79.csv is reviewed separately. These are working sheets, not blinded assessments.
- Identical cue, POS and hint combinations share a group. Proposed answers are suggestions only. Check all merge flags, overlapping cue fragments, possible answer prefixes, spelling ambiguity, offensive senses and replacement quality. The live sampler is unchanged.
- No candidate is cleared by generation. Determine the 12 investigations from evidence. Require explicit sense mapping, source review, matched learning and Arena policies, full validation including fairness simulations and release approval before integration. No Track A, schema, runtime or scoring changes are included.

## B.2 ranking and blind comparison

Run in CMD from Source-code\Backend with the existing virtual environment active. The two commands reuse the exact December B.1 index and decisions. They require fresh output folders, do not read the raw dictionary, and never import or publish content.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "RULES=%USERPROFILE%\Downloads\spanish_vocab_decisions.csv"
set "OUT=%DATA%\pilot45b2"
python -m app.modules.content.spanish_refine "%DATA%\es-v1-corrected" "%RULES%" "%DATA%\pilot45\index.json" "%OUT%\review"
python -m app.modules.reflex_arena.spanish_compare "%OUT%\review\catalogue.json" "%OUT%\arena"
~~~

Stop on any error. This comparison intentionally pins both files by hash. Changes to the spreadsheet require reviewing the corresponding draft cues and updating the pins. B.1 remains reproducible separately.

### What changed

The old rank counted only surface forms linked to a single interpretation. The hybrid score adds the exact headword's share of a contested spelling, divided by the number of known interpretations. Other contested inflections receive zero credit. The remaining mass stays unresolved. This is a conservative heuristic to compare with B.1. It cannot infer actual sense frequency. The rank is global before Arena filtering and can exceed 2,000 for included cards. Direct credit is part of contested evidence, so do not add all three columns.

The catalogue preserves multiple proposed senses, usage and topic labels, and references into the offline index. It includes held V1 entries for auditing. Entries are spelling/POS families, not published meanings. Source offsets refer to the original dictionary line and sense index. The independent evidence columns describe the selected dictionary suggestion only. Editorial cues and legacy comparators can differ from it. A missing locale label is inconclusive. No new sense IDs or learner cards are issued.

### Review order

1. Give reviewers blind.csv without key.csv. Compare the same 100 B.1 controls. Equal A/B texts are ties and [hold] means no suitable independent suggestion. Record which meaning is more useful, or reject both. Independent means generated from the dictionary without copying the baseline prompt. It is still the same underlying source.
2. Inspect controls100.csv and decisions124.csv. Correct rows are proposals. Retain keeps the original. Exclude and Investigate stay outside both candidates. Check form changes such as esforzar to esforzarse before assigning IDs.
3. Inspect holds.csv and replacements.csv together. Holds includes original IDs omitted from the refill by policy or evidence checks. Review every new entry. The filters do not certify safety. Common words may be missing because the source lacks unambiguous evidence or an eligible sense.
4. Compare refill.csv with reranked.csv using rank_changes.csv. The refill prioritizes eligible V1 comparators. The rerank applies the same rules in hybrid rank order. Both retain legacy wording for untouched baseline entries. Neither file is a replacement for candidate.json.
5. Rows with needs_merge_review flag proposed shared answers. Check English cue, hint and alternatives. Exact matches use the same group. Nonidentical fragments are leads only. The prefix check prevents automatic early completion within an answer set. The live sampler still requires separate group exclusion work.

Before publishing, review semantic quality and regional labels, resolve holds, confirm identities and accepted answers, review source attribution, and rerun fairness, session and scoring checks on the final pool. No runtime behaviour or schema changes are included.

## B.3 screening and refill

Use candidate.csv for team review. It preserves eligible baseline cards and fills vacancies in hybrid rank order. comparison.csv is the independent reranking alternative. Both are drafts. The selected rows have no final sense IDs for new entries. Never seed these CSVs directly or treat original_id as approval to change an existing meaning.

### Reproduce from B.2

From Source-code\Backend in the activated seed environment, run the B.2 commands above if the catalogue is missing. The saved pilot45 index and the original decisions CSV suffice. No dictionary re-extraction, database migration or service is needed. Choose fresh output directories. Run these commands individually in CMD.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "OUT=%DATA%\pilot45b3"
python -m app.modules.content.spanish_screen "%DATA%\pilot45b2\review\catalogue.json" "%OUT%\content"
python -m app.modules.reflex_arena.spanish_candidate "%OUT%\content\screened.json" "%OUT%\arena"
~~~

This comparison pins both the source and screened JSON hashes. A changed policy, data file or serialization requires review and regenerated hashes. All offline audit files can contain restricted spellings and must stay out of learner-facing views.

### Policy

- Honor all 67 exclusions, 12 investigations and earlier spelling restrictions. Preserve separate ordinary senses when only one POS is held.
- Screen Spanish targets and every answer, English prompts and hints, and available matching dictionary labels. Explicit, derogatory and vulgar material is held. Some terms are withheld conservatively for ambiguity. Keep ordinary educational terms about history, death or conflict eligible unless separately flagged.
- Quarantine doubtful senses separately from safety decisions. The hold lists are for review, not universal judgements about words or speakers. No regional quiz content is activated.
- Scrub alternate glosses from the downstream input. The complete B.2 evidence remains offline. Candidate CSVs retain review columns. Only approved prompts, hints and graded answers should ever reach a client.

### Read the results

- held.json covers Content exclusions and review holds across the catalogue. arena_holds.csv lists additional baseline holds at Arena selection. edits.json records proposed edits across the screened catalogue.
- additions.csv contains proposed replacements relative to V1. equivalent.csv contains exact shared tasks. Give extra attention to overlapping English fragments, regional alternatives and answer lengths.
- summary.json separates 100,000 independent spelling-aware first batches from a preview of 100 sessions with eight 30-word batches. The preview also rejects repeated task groups. The first simulation does not measure exposure under the group rule. Both use temporary family keys and the existing canonical effort formula.
- Before activation, review all wording and held senses, resolve IDs and source credits, rerun fairness with final identifiers and the integrated group rule, and verify the complete scoring and session flows. Current runtime behaviour is unchanged.

## C identity mapping

### Inputs and CMD

Start in Source-code\Backend with the existing environment active. Point B3 at the folder containing the original candidate.csv and comparison.csv from the B.3 review package. Use a new destination each time.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "B3=%DATA%\pilot45b3\arena"
set "RULES=%USERPROFILE%\Downloads\spanish_vocab_decisions.csv"
set "C=%DATA%\pilot45c"
python -m app.modules.content.spanish_identity "%DATA%\es-v1-corrected" "%RULES%" "%B3%" "%C%\mapping"
~~~

The original inputs are pinned byte-for-byte except for the canonical V1 JSON digest. Do not resave the input CSVs in Excel. The identity file is pinned separately for the offline acceptance module. A changed mapping requires review before updating that digest.

### Review method

- The controlled B.3 refill is the starting selection. Drop eleven entries with niche readings, ambiguity or poor isolated prompts. Replace them with eleven screened comparison cards. The dash in es_pilot_cues.json marks a withheld family, never a displayed cue.
- Use Content's make_word_id and the V1 namespace. Preserve existing UUIDs for same-meaning revisions. Reserve a distinct POS.2 for each proposed meaning change. Use POS.1 for first-time families and the changed reflexive lemma. Check against all V1 IDs and earlier exclusions. This allocator is specific to the single-sense V1 baseline. Freeze approved allocations in a persistent registry before a subsequent import.
- A new ID is not a progress transfer. history records old-to-proposed mappings only. Never cascade an exclusion or reinterpret an old score. Withheld entries stay in history. A new meaning or target requires editorial confirmation.
- The rank is the prior offline catalogue rank, not a sequential pool position or a Track A placement threshold. Keep prompts and alternatives local to the exercise. A short Arena cue must never overwrite an explanation in Content.
- Matching cue, POS and hint must share accepted spellings. Check identical English and Spanish spellings separately for competitive suitability. Inspect nearby synonyms even if cues differ. Keep old_cue and history internal as they may refer to rejected meanings.
- Review the changes for terminology, cultural usage, hidden hints, accent handling and suitability. Screening is heuristic. Do not approve solely on a dictionary match or a passing structural check.

Keep the original C mapping for the lesson importer and subsequent comparisons. The evaluator accepts original C or C.3 input. Verify the digest of the correct release before interpreting results.

## C.2 historical comparison

This checkpoint isolated timed giveaways from legitimate learning cards. Use the C.2 revision only to reproduce its historical digest. The current generator emits C.3.

### Reproduce in CMD

From Source-code\Backend with the existing virtual environment active. C is the directory containing the original C identity.json (the extracted C review ZIP also works). B3 contains the original B.3 comparison.csv. Use a fresh output directory.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "C=%DATA%\pilot45c\mapping"
set "B3=%DATA%\pilot45b3\arena"
set "C2=%DATA%\pilot45c2"
python -m app.modules.content.spanish_timed "%C%\identity.json" "%B3%" "%C2%"
~~~

Expected SHA-256 for the new identity.json is 3849346145afd6b662aa9429cf6350bd61b2c09de48a22ab60fe03bef9050851. All IDs are provisional.

### Historical C.2 checks

1. Check edits.csv against C. New sense proposals for reducir, mal, mayor, importar and periodo preserve earlier IDs for their prior readings. Importar reserves verb.2 for trade. Periodo now shares the time-span prompt with período. Confirm whether these warrant separate progress before freezing. Partir stays on its split reading. Cargar uses goods and truck as context.
2. Check timed_exclusions.csv (71 direct, 13 accent-only) and refill.csv (84 screened comparison additions). Accent folding is limited to leakage detection. The guard also checks accepted answers against cue and hint tokens and four-letter beginnings against hint words. Review near cognates separately.
3. Review overlaps.csv by fragment and part of speech (143 original groups). Inspect hint_review.csv for the remaining 37 groups with different answer sets. Check the actual hints, especially room, language and to go. Different wording alone cannot prove fairness. Review the merged groups too, including boss, half, job and place. Revisit the inherited media alternative for half. The grouping rule splits commas, semicolons and slashes. It cannot identify all paraphrases.
4. Check candidate.csv and history.csv. 2,000 cards give 1,928 cue/POS/hint combinations. The history tracks 2,000 original V1 records. Two excluded C additions have no V1 record. The 79 original holds remain excluded by identity. Historical texts may contain unsuitable content. Keep these internal. The automated policy checks target, answers, cue and hint. Fluent editorial and source review remain necessary, including every refill.

The review ZIP includes source credit and licence files. Retain those when sharing adapted data. The packaged editorial rules are adaptations under the same CC BY-SA 4.0 terms as the review data. See the project's third-party notices.

## C.3 timed selection

The timed review replaced 84 giveaways and preserved 2,000 entries. The following edits supersede C.2.

| Word | Cue | Hint |
|---|---|---|
| actitud | stance | mindset |
| cámara | chamber | of officials |
| asistente | assistant / attendee | — |
| lágrima | tear | from crying |
| determinar | to determine | establish a fact |
| dar | to give | general sense |

Establecer already occupies “to establish”. Regalar keeps the gift hint. Cámara changes from a room to an institutional chamber. Asistente broadens an attendee-only refill. Reserve noun.2 for both proposals and retain the earlier IDs for their earlier readings. Asistente remains an addition relative to V1. Revisit separate assistant and attendee senses for future sentence exercises.

- 2,000 cards, 1,928 distinct cue/POS/hint combinations, 195 retained cards edited since C, 84 replacements. The 37 remaining groups with differing answer sets have hints. Semantic ambiguity can still exist.
- 1,749 V1 IDs reused, 206 additions, 44 changed senses and one changed lemma. No duplicate IDs or word/POS pairs. No excluded or investigated V1 word/POS pair returned. Other parts of speech may remain.
- Exact spelling and accent-folded token leakage checks cover accepted answers. Hints also receive a four-letter prefix check. Accent folding never changes gameplay grading.
- Pinned identity.json SHA-256 is 04a5e7e9a8479612547c679a3037157f291c718e2c33a532ac2c1ead161ed596. The acceptance module recognizes original C and C.3 only. Match the report digest to this candidate before relying on it.

### Reproduce and evaluate

Use the original C mapping and B.3 comparison. The directory named by C3 must be new. Run the full simulations only when repeating acceptance.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "C=%DATA%\pilot45c\mapping"
set "B3=%DATA%\pilot45b3\arena"
set "C3=%DATA%\pilot45c3"
python -m app.modules.content.spanish_timed "%C%\identity.json" "%B3%" "%C3%"
certutil -hashfile "%C3%\identity.json" SHA256
~~~

Review candidate.csv, changes_since_C2.csv (ZIP supplement), edits.csv, history.csv, timed_exclusions.csv, refill.csv, overlaps.csv and hint_review.csv. Keep historical and restricted texts internal. Retain the supplied notices, attribution and data licence. Review source alignment before distribution. No review CSV is a seed file.

~~~cmd
python -m app.modules.reflex_arena.spanish_acceptance "%C3%\identity.json" "%DATA%\pilot45c3-acceptance"
~~~

Compare the identity digest and `passed` field in the acceptance report with the [recorded checks](../../../Documentation/Implementation/arena-acceptance.md#sampling). The review ZIP also contains a summary. Only the acceptance ZIP supplies the pinned statistical report. Its `EDITORIAL REVIEW REQUIRED` label remains meaningful even when the numerical gates pass. The earlier telemetry interruption was resolved before the accepted run.

Keep legitimate cognates eligible for now. The external estimate of 432 near matches lacks a reproducible similarity rule. If confirmed, uniform exposure implies 6.48 per batch on average. A cap of six could never preserve that average. Define the rule and measure per-batch frequency and player difficulty before comparing cap options against both fairness gates. No cap was applied.

Fluent review is deferred by the owner for V1 development. Revisit the 84 refills, ambiguous cues, regional usage, restricted senses and 100 controls. Keep Track A topics, sentence-level sense selection, quiz locale tags and detailed dialect work separate from timed selection.

## D reconciliation and E integration

Reconcile the original C and C.3 archives offline. D originally proposed all refills for general learning only. The later [refill policy](LEARNING_REFILLS.md) assigns 68 of the 84 additions to topics and keeps 16 general-only. The 401 original topic senses remain in order. The expanded catalogue has 469 distinct topic senses across 58 populated topics.

The 13 topic senses excluded from timed play span 11 topics. They stay eligible for learning. Keep existing topic order and empty placeholders. The dynamic common list is calculated by Track A at runtime, subject to placement and prior progress. The ID lists in the report describe membership only.

Preserve both representations for the 189 shared IDs with different cues, hints or accepted answers. Of these, 91 have different answer sets. Reconcile grading where lessons and timed prompts genuinely ask for the same sense. Keep deliberate target-specific exercises separate. The six new meanings are importar, cámara, mal, mayor, reducir and periodo. Never remap schedules by spelling. The local pilot keeps existing C readings for Track A, including older wording still needing review.

### Reconcile the archives in CMD

From Source-code\Backend in the activated environment, use original review archives. Adjust their locations as needed. The module opens no database session, makes no changes to either archive and refuses an existing output file.

~~~cmd
set "C=%USERPROFILE%\Downloads\Stage-4.5C-Review.zip"
set "C3=%USERPROFILE%\Downloads\Stage-4.5C.3-Review.zip"
python -m extra_content.reconcile_spanish "%C%" "%C3%" "%TEMP%\spanish-plan.json"
python -B -m pytest -q --noconftest -p no:cacheprovider ../Tests/Backend/test_ta35_import.py ../Tests/Backend/test_spanish_reconciliation.py
~~~

Both existing TA-3.5 importer tests and six synthetic reconciliation tests passed on the baseline plus these new files. The real manifest projection also succeeded. The review ZIP includes the generated plan and convenience CSVs. Keep the reports internal and preserve the original source archives and credits. These files are unsuitable as import commands or learner-facing content.

Content owns vocabulary writes. Preserve existing glosses and strict seed checks. Immersion owns placement, lesson state, FSRS schedules, progress and retry receipts. Arena reads frozen members for issuing and grading. Keep the approved V2 presentation separate from shared learning fields. Never move progress between meanings or rewrite prior sessions. Check [deployment readiness](../../../Documentation/Implementation/arena-deployment.md) before any hosted use.
