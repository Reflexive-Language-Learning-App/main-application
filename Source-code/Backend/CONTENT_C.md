# Stage 4.5C · Spanish identity review

This is an offline proposal for the December 2026 pilot. It does not publish a pool, update a learner or migrate a database. No entry in this proposal is automatically approved.

## Inputs and CMD

Start in Source-code\Backend with the existing environment active. Point B3 at the folder containing the original candidate.csv and comparison.csv from the B.3 review package. Use a new destination each time.

~~~cmd
set "DATA=%USERPROFILE%\arena-data"
set "B3=%DATA%\pilot45b3\arena"
set "RULES=%USERPROFILE%\Downloads\spanish_vocab_decisions.csv"
set "C=%DATA%\pilot45c"
python -m app.modules.content.spanish_identity "%DATA%\es-v1-corrected" "%RULES%" "%B3%" "%C%\mapping"
~~~

The original inputs are pinned byte-for-byte except for the canonical V1 JSON digest. Do not resave the input CSVs in Excel. The identity file is pinned separately for the offline acceptance module. A changed mapping requires review before updating that digest.

## Review method

- The controlled B.3 refill is the starting selection. Drop eleven entries with niche readings, ambiguity or poor isolated prompts. Replace them with eleven screened comparison cards. The dash in es_pilot_cues.json marks a withheld family, never a displayed cue.
- Use Content's make_word_id and the V1 namespace. Preserve existing UUIDs for same-meaning revisions. Reserve a distinct POS.2 for each proposed meaning change. Use POS.1 for first-time families and the changed reflexive lemma. Check against all V1 IDs and earlier exclusions. This allocator is specific to the single-sense V1 baseline. Freeze approved allocations in a persistent registry before a subsequent import.
- A new ID is not a progress transfer. history records old-to-proposed mappings only. Never cascade an exclusion or reinterpret an old score. Withheld entries stay in history. A new meaning or target requires editorial confirmation.
- The rank is the prior offline catalogue rank, not a sequential pool position or a Track A placement threshold. Keep prompts and alternatives local to the exercise. A short Arena cue must never overwrite an explanation in Content.
- Matching cue, POS and hint must share accepted spellings. Check identical English and Spanish spellings separately for competitive suitability. Inspect nearby synonyms even if cues differ. Keep old_cue and history internal as they may refer to rejected meanings.
- Review the changes for terminology, cultural usage, hidden hints, accent handling and suitability. Screening is heuristic. Do not approve solely on a dictionary match or a passing structural check.

## Acceptance and conditions for publication

The proposed offline evaluator is app.modules.reflex_arena.spanish_acceptance. Its positional inputs are the identity.json file and a fresh report directory. It compares the existing sampler with a preview that redraws batches containing equivalent tasks. Both must meet the original 100,000-batch exposure and effort thresholds with the proposed UUIDs. The preview also checks eight successive batches in 100 sessions. Live gameplay has not changed.

The acceptance run was interrupted by automatic review after a telemetry request. Verify the execution environment and keep outbound telemetry disabled before attempting a future run. No passing result is claimed here. Final acceptance requires the report, editorial approval, source review, final ID freeze and later integration checks.
