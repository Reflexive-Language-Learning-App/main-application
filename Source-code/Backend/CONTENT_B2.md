# Stage 4.5B.2 · Spanish review only

Run in CMD from Source-code\Backend with the existing virtual environment active. The two commands reuse the exact December B.1 index and decisions. They require fresh output folders, do not read the raw dictionary, and never import or publish content.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "RULES=%USERPROFILE%\Downloads\spanish_vocab_decisions.csv"
set "OUT=%DATA%\pilot45b2"
python -m app.modules.content.spanish_refine "%DATA%\es-v1-corrected" "%RULES%" "%DATA%\pilot45\index.json" "%OUT%\review"
python -m app.modules.reflex_arena.spanish_compare "%OUT%\review\catalogue.json" "%OUT%\arena"
~~~

Stop on any error. This comparison intentionally pins both files by hash. Changes to the spreadsheet require reviewing the corresponding draft cues and updating the pins. B.1 remains reproducible separately.

## What changed

The old rank counted only surface forms linked to a single interpretation. The hybrid score adds the exact headword's share of a contested spelling, divided by the number of known interpretations. Other contested inflections receive zero credit. The remaining mass stays unresolved. This is a conservative heuristic to compare with B.1. It cannot infer actual sense frequency. The rank is global before Arena filtering and can exceed 2,000 for included cards. Direct credit is part of contested evidence, so do not add all three columns.

The catalogue preserves multiple proposed senses, usage and topic labels, and references into the offline index. It includes held V1 entries for auditing. Entries are spelling/POS families, not published meanings. Source offsets refer to the original dictionary line and sense index. The independent evidence columns describe the selected dictionary suggestion only. Editorial cues and legacy comparators can differ from it. A missing locale label is inconclusive. No new sense IDs or learner cards are issued.

## Review order

1. Give reviewers blind.csv without key.csv. Compare the same 100 B.1 controls. Equal A/B texts are ties and [hold] means no suitable independent suggestion. Record which meaning is more useful, or reject both. Independent means generated from the dictionary without copying the baseline prompt. It is still the same underlying source.
2. Inspect controls100.csv and decisions124.csv. Correct rows are proposals. Retain keeps the original. Exclude and Investigate stay outside both candidates. Check form changes such as esforzar to esforzarse before assigning IDs.
3. Inspect holds.csv and replacements.csv together. Holds includes original IDs omitted from the refill by policy or evidence checks. Review every new entry. The filters do not certify safety. Common words may be missing because the source lacks unambiguous evidence or an eligible sense.
4. Compare refill.csv with reranked.csv using rank_changes.csv. The refill prioritizes eligible V1 comparators. The rerank applies the same rules in hybrid rank order. Both retain legacy wording for untouched baseline entries. Neither file is a replacement for candidate.json.
5. Rows with needs_merge_review flag proposed shared answers. Check English cue, hint and alternatives. Exact matches use the same group. Nonidentical fragments are leads only. The prefix check prevents automatic early completion within an answer set. The live sampler still requires separate group exclusion work.

Before publishing, review semantic quality and regional labels, resolve holds, confirm identities and accepted answers, review source attribution, and rerun fairness, session and scoring checks on the final pool. No runtime behaviour or schema changes are included.
