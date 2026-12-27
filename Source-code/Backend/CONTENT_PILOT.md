# Spanish content pilot · December 2026

Review only. No database or network access is required. Run from Source-code\Backend with the existing seed environment (wordfreq 3.1.1). Keep inputs and outputs outside Git. Use new paths for each run. The public dictionary phase reads a large JSONL file and can take several minutes. Allow memory for the full index.

## CMD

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

## Interpreting outputs

- preflight/decisions.json records the 124 dispositions and the 40 proposed cues. These cues are curated for this specific CSV. Revisit CUES if editorial choices change. Retain leaves existing wording unchanged.
- index.json retains candidate meanings, raw qualifiers, tags, topics, example counts, source line and zero-based sense offsets, and inflection evidence. Look up full examples in the original source subject to reuse rights. Keep existing attribution and data notices with derivatives.
- A form with multiple plausible heads, another POS or name evidence contributes only to contested mass. Unique mass is measured relative to available dictionary links, not actual sense usage. Frequency units are 10^-12. Shared forms appear under each linked head for inspection. Never sum contested totals across heads. Review high-impact changes and expression-dependent forms manually.
- review/catalogue.json is an offline shortlist. Original IDs identify previous records only. The new target esforzarse, changes of sense, proposed new words and retained alternative senses still require identity review. No new UUIDs are published. One cue per candidate is proposed. The full dictionary index retains other meanings. Regional and topic labels remain unverified.
- arena/provisional2000.csv keeps 1,921 baseline comparators, including pending corrections, and refills 79 vacancies. arena/rerank2000.csv shows a separate full re-selection in conservative rank order. Compare these before adopting any membership changes. Rank is catalogue position, not a new learning order.
- pilot117.csv includes all original decisions including holds. controls100.csv samples unaffected V1 rows after refill by POS and four original frequency bands with seed 20261227. replacements79.csv is reviewed separately. These are working sheets, not blinded assessments.
- Identical cue, POS and hint combinations share a group. Proposed answers are suggestions only. Check all merge flags, overlapping cue fragments, possible answer prefixes, spelling ambiguity, offensive senses and replacement quality. The live sampler is unchanged.
- No candidate is cleared by generation. Determine the 12 investigations from evidence. Require explicit sense mapping, source review, matched learning and Arena policies, full validation including fairness simulations and release approval before integration. No Track A, schema, runtime or scoring changes are included.
