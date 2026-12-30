# TA-4 · Sentence practice

**Planning proposal · Spanish pilot.** [Build ladder](../../Implementation/Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md) · [V1 scope](track_a_v1.md) · [Topic lessons](ta-3.5.md) · [Arena interface proposal](arena-intersection.md)

Can a learner recognise a pattern in a sentence they have never practised, using vocabulary they already understand?

## What the learner chooses

Keep one Topic Library. Each topic opens a page with Vocabulary and Sentence practice. Show Jumbler and Cloze even when unavailable. Explain the next step in text beside the lock. Use a visible disabled state with readable contrast.

Food starts with its own vocabulary. Recompute available sentences as each batch of up to five senses finishes, including a short final batch. Count shared progress from other topics. Use the actual senses the sentence needs. Five arbitrary words cannot unlock a sentence about an unrelated food. Never require all 100 words in a large topic before the first useful exercise.

Offer a deliberate **Unrestricted learning** preference, off by default. It bypasses both vocabulary locks and preparation prompts. Keep progress and due dates intact. Proposed scope is per learner and language. The setting cannot supply missing content or restore withdrawn material.

## Three roles in one sentence

For “¿Quiere usted agua?” in Food, the lesson might teach forming a polite question. The author identifies three roles.

| Role | Example | Behaviour |
| --- | --- | --- |
| Topic vocabulary | agua | Its progress controls normal access to this item. |
| Supporting knowledge | usted as formal singular you | Offer preparation when unfamiliar. |
| Teaching target | The question pattern, including quiere | Introduce it in the lesson. Never demand prior knowledge of the target. |

Roles depend on the exercise. Personal Pronouns might teach *usted* directly. In “Quiero agua”, the verb expresses first person without an explicit *yo*. Allow concept links without pretending an absent word occurs in the text. A known infinitive alone does not establish knowledge of its forms.

Offer foundations such as personal pronouns and numbers through familiar topics. The final grouping of grammar topics remains open. Use controlled contrasts such as *yo quiero*, *tú quieres* and *nosotros queremos*, then vary the surrounding words and occasionally omit the pronoun where natural.

## Preparation without a forced detour

Check the supporting items of the upcoming exercise against shared learner progress. Only missing support triggers a recommendation. Topic completion is context, never a percentage threshold.

> **A little preparation may help**
>
> This exercise uses *usted* (formal “you”). You haven't studied it yet.
>
> **Personal Pronouns · 6 of 8 items completed (75%)**
>
> Learn now · Continue anyway

- **Learn now** uses a filled yellow button, dark text and a book icon. Open the full recommended topic at its existing progress. Preserve the original activity for return. Do not generate a lesson containing only the missing word.
- **Continue anyway** uses an orange outline and warning triangle. Continue immediately. Remember the choice through resume of this attempt. Neither choice awards credit.
- If a word is due, say it is due for review and offer Review. If it is still being learned, say so. Never tell someone to finish a completed topic. Keep the message and actions understandable without colour.

At 25% completion with all needed support familiar, proceed. At 75% with *usted* missing, offer preparation. A completed topic can still contain a due word. See [familiarity policy](arena-intersection.md#familiarity) for the distinction.

## Practice and feedback

Jumbler reconstructs reviewed chunks of a short sentence. Cloze masks a target for typed recall or a choice among plausible alternatives. Keep the V1 starting point of 4–8 words for Jumbler. Record accepted alternatives before release. Exclude ambiguous prompts when the grader cannot distinguish valid answers.

Give each teaching sentence one home topic. Reuse words and patterns across topics. Shuffle across sessions and both exercise types using recent sentence IDs, patterns and vocabulary. Prefer unseen examples. Lower the weight of recent repeats and near duplicates. Allow deliberate contrasts and spaced returns. Two or three days is a trial interval, not a fixed rule. Relax recency for a small pool before repeating immediately. Preserve content eligibility throughout.

| Evidence after a miss | Proposed response |
| --- | --- |
| Possible vocabulary lapse | Check the meaning separately, then try it in another sentence. |
| Meaning intact, pattern missed | Offer a contrast with familiar words and retry the construction in a fresh example. |
| Ambiguous, typo or plausible alternative | Give neutral feedback. Avoid changing word familiarity on this evidence. |

Jumbler supplies the words, so incorrect ordering alone cannot diagnose forgotten vocabulary. Follow [learning integrity](../../Foundational/learning-integrity.md) and TA-3.5's precedent. A revealed solution counts as practice. Revisit the missed skill after intervening tasks. When possible, keep the original sentence for a later session. Immediate hint order remains a pilot choice. Generated grammar cards belong to TA-6.

## Before implementation

1. Resolve G2 with Content. Pick a reviewed bilingual source, check redistribution terms and assign seed ownership. Trial one Spanish topic. Count usable sentences, uncovered senses and alternate examples per pattern, including function words absent from the original seed.
2. Prototype stable sentence IDs linked to vocabulary sense IDs, surface spans, pattern IDs, teaching roles, chunks, translations and accepted answers. Keep exposure history separate from vocabulary schedules. Check near duplicates during content review.
3. Rerun the baseline. Verify both exercises can be generated and graded, the lock and bypass work, preparation resumes correctly, and a tiny pool cannot stall. Check that skipping preparation never creates learning records.
4. Reserve unseen examples before the pilot. Compare performance on practised and unseen sentences with matched vocabulary, including a delayed check. Record hint use and distinguish meaning from order errors. Agree success criteria before collecting results. Familiar examples alone cannot demonstrate transfer.

These are proposed checks. No TA-4 implementation or learner results are claimed.
