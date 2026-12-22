# Track A — Picture Match (idea)

> **Status:** Idea, **[Later]**. Not agreed, not staged, nothing built. Recorded on 2026-12-22 with an assessment so it is not lost and not mistaken for a decision.
> **Related:** [`learn_by_topic.md`](learn_by_topic.md), [`track_a_v1.md`](track_a_v1.md) (A3's images, `word_images`, `is_visualizable`), [`../../Foundational/project_axioms.md`](../../Foundational/project_axioms.md).

## 1. The idea

A reCAPTCHA-like submenu: the learner is shown several images and a word in the language they are learning, and picks the matching image. Image sets that are already labelled in English could be reused: English label → our English meaning for a word → the target-language word. The idea came from the owner and has not been thought through in detail.

## 2. Assessment

This is one opinion, written for discussion.

**What is good about it**
- Linking a picture to a word is well-established vocabulary teaching, and it is exactly what A3's "dual-coded" images were meant to do.
- It needs little typing, so it can be a light, quick step in a lesson.
- It fits the desktop product: keys 1 to 4 can choose an image.

**What limits it**
- **It only works for words you can picture**: concrete nouns, some animals, foods and objects. Verbs, adjectives, abstract words and all function words do not picture well. How many of the 2,000 words are picturable is unknown until someone counts.
- **Choosing a picture is recognition, not recall.** It is easier than typing, so it should help introduce a word, not stand in for the typed answer that decides the review schedule.
- **The English mapping is not free.** Image labels and our meanings need matching by a person for words with several senses (bank, bat). Our `sense_tag` helps, but it is manual work.
- **Images carry licences.** Each image needs a recorded source and licence ([`../../../DATA_LICENSE.md`](../../../DATA_LICENSE.md) and the third-party notices already track data). Reusing Google's own CAPTCHA images is not possible.
- **"Pick every matching tile" is a poor exercise here.** It is slow and a lucky guess can pass. Choosing one image out of four, with wrong choices from the same topic, teaches more per second.
- Picture-choice exercises already exist in other apps (Axiom 3), so it adds identity only through how it is done: our topics, our words and keyboard-first.

**Where it would fit best:** as one step inside a Learn lesson ([`learn_by_topic.md`](learn_by_topic.md) P1, the "recognise it" step) for picturable words, not as a separate game.

## 3. Proposed rule if it is built

Picture matches never count as a review of a due word. At most they take a new word from introduced to recognised; the typed answer still decides scheduling.

## 4. The test before any build (Axiom 1)

**Question:** for concrete nouns, does picture matching during learning raise next-day typed recall compared with text-only learning?

**Smallest experiment:** hand-pick about 20 picturable words with 4 images each, no new code beyond a page. Give half the testers text-only learning and half text plus picture matching, then ask them to type all 20 the next day. With a handful of testers this is only directional. The bar should be set before running; a suggested starting point is that the picture group recalls at least 10 percentage points more words on average.

## 5. Open

| # | Question |
|---|---|
| I1 | How many of the 2,000 words can be pictured? |
| I2 | Where images come from, and under which licences. |
| I3 | Who does the English-meaning mapping, and who reviews it. |
| I4 | One choice among four, or a grid; how wrong choices are picked. |
| I5 | Storage and delivery of images (the older design cached them in object storage). |
