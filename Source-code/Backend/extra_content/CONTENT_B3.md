# Stage 4.5B.3 · Spanish offline review

Use candidate.csv for team review. It preserves eligible baseline cards and fills vacancies in hybrid rank order. comparison.csv is the independent reranking alternative. Both are drafts. The selected rows have no final sense IDs for new entries. Never seed these CSVs directly or treat original_id as approval to change an existing meaning.

## Reproduce from B.2

From Source-code\Backend in the activated seed environment, run the B.2 commands in CONTENT_B2.md if the catalogue is missing. The saved pilot45 index and the original decisions CSV suffice. No dictionary re-extraction, database migration or service is needed. Choose fresh output directories. Run these commands individually in CMD.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "OUT=%DATA%\pilot45b3"
python -m app.modules.content.spanish_screen "%DATA%\pilot45b2\review\catalogue.json" "%OUT%\content"
python -m app.modules.reflex_arena.spanish_candidate "%OUT%\content\screened.json" "%OUT%\arena"
~~~

This comparison pins both the source and screened JSON hashes. A changed policy, data file or serialization requires review and regenerated hashes. All offline audit files can contain restricted spellings and must stay out of learner-facing views.

## Policy

- Honor all 67 exclusions, 12 investigations and earlier spelling restrictions. Preserve separate ordinary senses when only one POS is held.
- Screen Spanish targets and every answer, English prompts and hints, and available matching dictionary labels. Explicit, derogatory and vulgar material is held. Some terms are withheld conservatively for ambiguity. Keep ordinary educational terms about history, death or conflict eligible unless separately flagged.
- Quarantine doubtful senses separately from safety decisions. The hold lists are for review, not universal judgements about words or speakers. No regional quiz content is activated.
- Scrub alternate glosses from the downstream input. The complete B.2 evidence remains offline. Candidate CSVs retain review columns. Only approved prompts, hints and graded answers should ever reach a client.

## Read the results

- held.json covers Content exclusions and review holds across the catalogue. arena_holds.csv lists additional baseline holds at Arena selection. edits.json records proposed edits across the screened catalogue.
- additions.csv contains proposed replacements relative to V1. equivalent.csv contains exact shared tasks. Give extra attention to overlapping English fragments, regional alternatives and answer lengths.
- summary.json separates 100,000 independent spelling-aware first batches from a preview of 100 sessions with eight 30-word batches. The preview also rejects repeated task groups. The first simulation does not measure exposure under the group rule. Both use temporary family keys and the existing canonical effort formula.
- Before activation, review all wording and held senses, resolve IDs and source credits, rerun fairness with final identifiers and the integrated group rule, and verify the complete scoring and session flows. Current runtime behaviour is unchanged.
