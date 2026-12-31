# Track A through TA-4 and Reflex Arena

**Interface proposal for joint review.** Can personalised sprint practice help a learner recover a slipping word without distorting Ranked play or interrupting sentence learning after one slow answer?

[TA-4](ta-4.md) · [Track A flows, §7](track_a_v1.md) · [Arena interlocks, §15](../reflex_arena.md) · [Content pipeline](../../../Source-code/Backend/extra_content/CONTENT_PIPELINE.md)

## What exists and what changes

TA-1 schedules reviews. TA-2 stores progress per learner and vocabulary sense. TA-3 grades answers. TA-3.5 adds topic lessons and first scheduling on successful recap. TA-4 would read familiarity when selecting sentences. Track A must work for learners who never sprint.

Today Arena selects a versioned Open pool and stores graded outcomes in `sprint_runs.word_log`. It does not personalise that pool from Track A or write back to FSRS. This proposal defines a boundary now. The explicit Add to Study Deck action stays at TA-7. Closed pools and automatic feedback stay at TA-8 pending joint approval.

Content owns sense identity and approved inventories. Immersion owns learning history, familiarity, lesson selection and schedules. Arena owns sprint design, pool selection, scoring and run evidence. Use public Python functions in the modular monolith. No new browser endpoints, cross-module table writes or synchronous calls per keystroke.

## Familiarity

Distinguish topic completion, current familiarity and eligibility for a particular sprint. A due sense needs review. A future due date alone is insufficient because even a recent failure can schedule a future attempt.

Proposed pilot rule pending O2: an active sense in FSRS Review with `due > now` is familiar. Learning and Relearning do not qualify. At the due instant, offer review without erasing prior completion. Treat unavailable content separately from unseen vocabulary. Use one server timestamp per batch. Keep this rule replaceable behind Immersion's API. No independent learned flag is required.

A learner can finish the first Food batch while its cards are still in Learning. The pilot must check whether this delays sentence access too much. Keep the batch milestone distinct from the stricter supporting-word check. Unrestricted navigation never manufactures familiarity.

## Proposed public API

Illustrative signatures only. The caller supplies the authenticated learner from server context. IDs refer to stable senses, never display strings. Use the project's async database session convention.

```python
# Immersion reads shared progress in one batch for TA-4.
# Return one status per requested ID, including unavailable IDs.
async def get_familiarity(db, user_id, language_code, word_ids) -> dict[UUID, Status]: ...

# Immersion returns familiar candidate IDs for personal practice.
# Arena intersects them with the allowed language, mode and pool version.
async def get_studied_pool(db, user_id, language_code) -> set[UUID]: ...

# Future TA-7. Explicit learner request only. Preserve existing progress.
async def add_to_study_deck(db, user_id, word_id) -> DeckResult: ...

# Future TA-8. Accept graded observations after a committed run.
# Return an applied, duplicate, ignored or rejected result per item.
async def record_reflex_outcomes(db, user_id, run, items) -> list[Receipt]: ...
```

Suggested statuses are unseen, learning, familiar, due, relearning and unavailable. For available scheduled words, due takes priority when the scheduled instant arrives. Deck results distinguish added, already present and unavailable. Adding a word never certifies recall. The batch write combines the proposed rating and speed evidence flows in §7. The precise names and mapping remain open to both owners.

## Which evidence crosses the boundary?

| Source | Proposed treatment |
| --- | --- |
| Ranked or Arithmetic | No feedback into familiarity, scheduling or personalised selection. Preserve competitive scoring. |
| Unranked Open | No automatic writes. Future explicit deck opt-in applies only to selected words. |
| Future Unranked Closed | Use eligible studied senses. Share verified outcomes only under the agreed practice policy. |
| Future Zen Closed | Same policy only if the mode gains an authorised persistence path. Client-only play cannot supply verified run evidence. |
| Learning-only vocabulary | Continue Track A reviews. A separate Unranked inventory requires Arena approval. Never silently widen the frozen pool. |

For example, the Spanish reconciliation kept 13 topic senses outside timed play. A competitive exclusion alone cannot establish suitability for casual play. Check why each item was excluded. Ambiguous or defective cues need correction first.

## Run evidence and safeguards

After scoring, Arena projects a small event from its own records. Verify ownership, language, mode, pool version, membership and event order against the accepted run. Never accept a browser-supplied grade or a caller-selected account.

| Scope | Fields | Purpose |
| --- | --- | --- |
| Run | Stable run ID, server completion time, language, mode, pool kind and version, modality | Establish provenance and compare like practice conditions. |
| Item | Event index, sense ID, server outcome (solved, skipped or mismatch) | Identify the attempt and distinguish missing evidence from a wrong answer. |
| Optional signals | Reaction milliseconds, deleted units, effort units and input method if available | Interpret latency relative to comparable attempts. Omit unreliable values. |

Send no raw typed answers, keystroke streams, credentials, personal profile or entire lesson history. Do not infer a miss from an unfinished prompt. Timing and deletions are client observations. Sprint latency includes typing, while Track A uses time to first key. Keep these metrics separate.

Use a unique receipt per learner, run and event index. Commit receipt and accepted effect together. Identical retries return the prior result. Reject conflicting reuse. Ignore stale evidence superseded by a newer confirmed review. A failed handoff must leave the saved sprint intact. Replay from the authorised saved run without rescoring. If a personal pool is too small, offer a clearly labelled alternative.

## What the learner should experience

Suppose a learner previously recalled *agua* but repeatedly skips it during eligible practice. A proposed first response is a private suggestion to review it. A later unaided Track A answer can confirm whether relearning is needed. A slow accented answer, one skip or a sentence-order error alone must never mark a word forgotten. A fast sprint must never certify grammar knowledge.

Start with suggestions only. Before automatic scheduling, agree O1 (write ownership), O2 (eligibility), O5 (rating rules), opt-in, retention and deletion handling. Arena decides how optional modes are presented. Track A retains review coverage for non-players.

Compare next-day unaided recall after suggested practice with ordinary review. Check false alarms, ignored suggestions and interruptions per session. Verify duplicate delivery, stale events, wrong accounts, excluded modes, small pools and service failure. A replayed run must produce zero extra review records. Ranked scores and pool membership must remain unchanged.
