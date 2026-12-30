# Track A V1 compromises (TA-1 to TA-3.5)

Accepted for V1. Review each one later. The decisions they qualify are in [`../design-notes.md`](../design-notes.md#track-a-immersion-v1-core-loop-ta-1-to-ta-3).

| V1 behaviour | Review when |
|---|---|
| Example sentence, audio and image are empty placeholders; no word-to-sentence link | TA-4 |
| 1.5 s, 1.5x, run of 3, 15 and 50 samples are untuned starting values (`immersion/rating.py`) | Real `review_logs` data exists |
| The fast-answer run carries across sessions | Same |
| Response time and deleting are reported by the client and not verified; this only affects the learner's own schedule | Telemetry feeds anything shared |
| Words due again in minutes are not repeated within the open session | Playtesting |
| Legacy mixed sessions include new answers. Topic recall keeps the answer out of the prompt. | Competitive use |
| The slow-reflex slice is empty | TA-8 |
| Focus Track has no effect on word choice | TA-5 |
| Review history does not record the card state before a review | The FSRS optimizer is planned |
| Spanish has a mapped layout and system input. Other layouts remain unverified. | Second language |
| The local pilot covered resume and graduation. Device checks, hosted acceptance and next-day recall remain open. | Before release |
