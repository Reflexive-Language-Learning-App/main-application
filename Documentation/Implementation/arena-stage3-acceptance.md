# Spanish Reflex Arena · Stage 3 acceptance

**Done · 21 December 2026.** The project owner accepted the reviewed Spanish pool for V1 after the top-100 review and separate 50-word sample. The Track A lead approved the shared schema. Revisit content issues during V1 playtesting. Acceptance covers offline generation and backend import. The client still uses fixtures.

[Implementation ladder](Reflex%20Arena%20%E2%80%94%20Initial%20Implementation%2C%20Spanish%20Pilot.md) · [Import guide](../../Source-code/Backend/ARENA_STAGE3.md) · [Data licence](../../DATA_LICENSE.md) · [Credits](../../THIRD_PARTY_NOTICES.md)

## Acceptance evidence

The same reviewed input produced stable IDs and a balanced pilot pool. Two imports into one fresh PostgreSQL 16 database left 2,000 distinct vocabulary IDs, one pool and 2,000 memberships. The separate importer leaves the generator's `applied: false` dry-run flag unchanged.

| Check | Result |
|---|---|
| Backend tests | 108 passed, including 9 quality regressions |
| Latest frontend baseline | 449 passed in 23 files |
| Independent 30-word batches | 100,000 at seed 20261220 |
| Word appearances | 1,394–1,630, within 1,350–1,650 for every ID |
| Total effort | Mean 212.21852, with 99.92% within ±10% (minimum 95%) |
| Review | 243 corrections including 60 exclusions, zero unresolved collisions or unused overrides |
| Distribution | 989 nouns, 599 verbs, 325 adjectives, 87 adverbs |

The seed pipeline excluded 108 ambiguous function-word forms from frequency aggregation. The accepted pool keeps 71 identical English and Spanish prompts for playtesting. Fourteen of the first 20 words are verbs. Track A may try the soft mix in the ladder for new words only. Do not reorder scheduled reviews.

## Import identity

Spanish `es`, pool version 1, pipeline 2, wordfreq 3.1.1 large, Kaikki snapshot label 2026-12-20. Digest values below use the generator’s SHA-256 conventions. Use the **candidate** value for the importer. The review token belongs only to the seed command.

| Item | SHA-256 |
|---|---|
| Candidate | `87b2a5b04d465894f63e94e1768b8d49e00cd4a12ca364ff3fb94dbf7fb5ff89` |
| Review | `ad9f0856f859eee3916fc4ebc6e09cbf874ec89f39ed260f92e67c4f827eafc9` |
| Kaikki JSONL bytes | `336903d1290968d77bd361c620d7d799ad7a7a9bc6ad353ec35954f2e15fbe6f` |
| Corrections | `1ec6d563a0c0e37cea5782248e7923726f84828fe767ecca9b80912331dacd79` |
| Membership | `747cf01e1b09ef6a34a8c0b3b2406554a5ba8010ac2f7a0e75d9499d5aae1a0b` |
| Frozen prompts and grading | `e4fea97d57a6f9fb408fb7fcfc6c0a0847cf0abd3adb64165be3ee70c960fc4d` |

Keep any earlier experimental V1 database separate. Never overwrite an existing frozen pool. A changed published pool requires a new version and board.

## Handoff

- **TA-2.** After TA-1 and branch integration, use revision `a30e5c01ab12` and `from app.modules.content import make_word_id`. Check the actual head before creating a migration. Progress references `vocabulary.id`. Use fixtures for isolated tests or the accepted snapshot for integration.
- **Stage 4.** Resolve the shared Identity export (#43), confirm test approval and rerun the baseline. Use frozen member prompts and grading. Prevent duplicate canonical spellings across issued batches while preserving separate senses. The current tests establish UUID uniqueness only.
- **V1 playtest.** Check repeated spellings such as *mejor*, cognate difficulty, ambiguous clues, hints and the initial learning mix. Log the word ID and pool version for each finding. Complete public attribution and licence review before launch.
