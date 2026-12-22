# Track A V1 compromises (TA-1 to TA-3)

Accepted for V1. Review each one later. The decisions they qualify are in [`../design-notes.md`](../design-notes.md#track-a-immersion-v1-core-loop-ta-1-to-ta-3).

| V1 behaviour | Review when |
|---|---|
| Example sentence, audio and image are empty placeholders; no word-to-sentence link | TA-4 |
| 1.5 s, 1.5x, run of 3, 15 and 50 samples are untuned starting values (`immersion/rating.py`) | Real `review_logs` data exists |
| The fast-answer run carries across sessions | Same |
| Response time and deleting are reported by the client and not verified; this only affects the learner's own schedule | Telemetry feeds anything shared |
| Words due again in minutes are not repeated within the open session | Playtesting |
| The session response includes the answers for new words | Anything competitive uses it |
| The slow-reflex slice is empty | TA-8 |
| Focus Track has no effect on word choice | TA-5 |
| Review history does not record the card state before a review | The FSRS optimizer is planned |
| Only Spanish has extra-letter buttons; answers use the OS keyboard, not the Arena key-mapper | A second language, or Track A gets keybindings |
| Not yet checked in a real browser, against Neon, or with the full Spanish pool | Before release |
