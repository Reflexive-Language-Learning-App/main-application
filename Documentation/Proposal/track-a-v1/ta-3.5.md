# TA-3.5 · Lesson completion and interrupted practice

Pilot implementation, 28 December 2026. See [rollout](../../../Source-code/Backend/extra_content/TA35.md). See [Learn by Topic](learn_by_topic.md) and [current evidence limits](../../Foundational/learning-integrity.md).

Can a learner switch topics, resume or restart without losing accepted work or receiving credit for a skipped recall?

## Working decisions to revisit

- Teach each new sense, check recognition, require unaided typed recall and require another unaided typed recall during recap. Revisit misses later in the lesson. A reveal is practice. Revisit the rule using next-day unaided recall, completion and abandonment, especially for one-word lessons where real spacing is limited.
- Retain **Most common words** as a built-in topic for eligible vocabulary, including words outside authored topics. Use existing frequency order and shared sense progress. Revisit coverage and duplication once more topics are populated.
- A separate prior-knowledge shortcut remains open. The existing TA-3 button alone cannot establish mastery.

## Pilot interruption policy

Save automatically after each server-accepted step. Offer Resume, Start over and the freedom to pick another lesson immediately. Offer another lesson after completion without a daily cap. Keep incomplete new senses outside scheduled review. Existing due reviews remain due.

Example with five words: if three have passed recap, resume with the two remaining. The pilot schedules each completed sense immediately in the same transaction as the saved cursor. A miss during practice gives Hard on eventual graduation, otherwise Good. Revisit both ratings and word-level scheduling against later recall. Restart preserves recorded misses and completed schedules.

## Cases to check before shipping

| Situation | Proposed behaviour |
|---|---|
| Close after a miss or reveal | Restore the outstanding recall requirement. A fresh prompt replaces any revealed answer. |
| Restart repeatedly to get easier items | Restart practice on the same lesson. Preserve prior attempts and outstanding requirements. |
| Retry after loss of acknowledgement or resume in two tabs | Bind each issued step to learner, lesson attempt, sense and revision. Accept a step once and return the latest cursor on retry. |
| Complete the same sense through another topic | Reconcile against shared progress before resuming and at completion. Never create a second first review or move an existing due date. |
| A cue changes during the break | Use the issued revision if still valid. Withdraw defective prompts without penalty and explain the change. |
| Copy answers or consult notes | Separate reveal and recall screens. Avoid putting answers in recall payloads. Permit paste and assistive input. Measure later recall separately. |
| Finish many lessons quickly | Permit continued learning. Report completed lessons separately from later successful reviews. Confer no competitive credit by default. |

Run these cases with a fresh learner and a returning learner. Compare saved steps, pending recalls, review logs and due dates before and after each interruption. The browser pilot resumed Colours at three of five and produced exactly five first reviews, including one Hard after a miss. Other scenarios remain acceptance checks. No next-day recall study has been run.

## Spanish data and keyboard pilot

The supplied Stage-4.5C-Review.zip supersedes workbook inference for this local pilot. The [rollout guide](../../../Source-code/Backend/extra_content/TA35.md) documents the exact input, two-database checks, membership, history and keyboard controls. The C proposal remains separate from C.3 and frozen Arena V1.

Spanish typed practice and reviews now share Arena physical bindings, with an optional system layout. Browser checks covered ñ, five acute vowels, ü, accent cancellation, selection replacement and layout switching in both views.
