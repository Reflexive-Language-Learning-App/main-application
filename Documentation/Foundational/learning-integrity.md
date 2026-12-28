# What Track A progress proves

Scope at TA-3, revision `5a048bf`. This records the limits of the shipped loop. [TA-3.5 discussion](../Proposal/track-a-v1/ta-3.5.md) covers proposed changes.

## What can distort the record

The [Immersion routes](../../Source-code/Backend/app/modules/immersion/routes.py) grade answers on the server. For new words the session also supplies the answer so the study card can teach it. A correct submission may reflect copying, a recent reveal, outside help or independent recall. The server cannot distinguish these from the text alone.

- A learner can look at the answer, then reproduce it immediately. The client reports whether the learner just studied it. That flag affects fast-answer credit. It cannot certify unaided recall.
- Timing and deletion signals come from the client. They can change the rating. Slow typing, input methods and interruptions also affect these signals, so speed alone cannot establish misconduct.
- A first skipped or wrong answer can create a progress row with an Again rating. Counting rows as learned words overstates achievement.
- The answer route checks the word and due state without requiring an issued lesson step. An answer ID identifies a submission for retries. It cannot attest that a recognition or recap step occurred.
- The server reads the current word again at submission. Editing accepted answers mid-session can change grading even when the learner did everything correctly.

## Existing protections and limits

The per-learner lock, answer ID check and due check protect scheduling against duplicate writes and premature reviews. They do not establish durable memory. A shared word ID preserves review history across reseeding, so changing its meaning in place can misattribute past performance.

Treat the schedule as a personal practice aid. The [V1 compromises](out-of-scope-for-v1/track-a.md) flag client telemetry and disclosed answers for reconsideration before shared or competitive use.

## Interrupted practice

A hidden window, a restored draft or a first response after ten minutes
provides no reliable speed evidence. The scheduler still grades correctness.
Paste and replacement count as editing. An unconfirmed submission is never
reported as completed. The server commits the schedule, log and review
receipt together. A receipt holds a fingerprint of the request and the
original grading response, including the canonical answer and due time.
The fingerprint supports retry comparison. It is not proof of recall.

Lesson cards keep their issued answer set through an edit. A suspension
takes priority over that snapshot. Resume must recheck eligibility before
grading. Unsent input is a tab-local draft, keyed to the lesson token or
review word. Only the same returning account may recover it. Explicit
logout clears it. The durable learner record is the server cursor and
confirmed reviews. A closed tab or disabled storage may lose unsent input.
