# Track A — Learn by Topic (direction after review)

> See [TA-3.5](ta-3.5.md) for the working answer to O4 and the interruption discussion.

> **TA-3.5 is development-complete.** See the [implemented decisions](../../Foundational/design-notes.md#ta-35-topic-lessons). The original proposal below is dated 2026-12-22. TA-9 and TA-10 are historical stage labels.
>
> **Implemented:** curated topics and Start here, up to five senses, recognition and typed recall, separate Learn and Review, a dismissible due reminder and Spanish keyboard support.
>
> **Still open:** a separate prior-knowledge shortcut and broader language support. Validate the pilot lesson size and grading rules against learner outcomes before treating them as settled.
> **Why it exists:** a review of TA-1 to TA-3 found Track A not up to spec. The built loop works as a **refresher**, but there is no way to choose what to learn.
> **Related:** [`track_a_v1.md`](track_a_v1.md) (the earlier V1 proposal, which this doc partly overtakes: see §6), [`picture_match.md`](picture_match.md) (a separate idea), [design notes](../../Foundational/design-notes.md#track-a-immersion-v1-core-loop-ta-1-to-ta-3) (what TA-1 to TA-3 do), [`../../Foundational/project_axioms.md`](../../Foundational/project_axioms.md).
> **Labels:** **Agreed** = stated by the project owners in conversation, recorded here · **Proposed** = a suggestion nobody has committed to · **Open** = to decide before the stage that needs it.

---

## 1. What review found

- TA-1 to TA-3 build a queue: due reviews plus up to 8 new words, mixed in one session, with no choice for the learner.
- The reviewer's verdict: as built it **works well as a refresher** that shows how much of the earlier words the learner remembers. Mixing learnt and new words in one flow does not work.
- The missing part is the main one: **the learner should choose what to learn**, from the words collected so far, in the language they picked.

## 2. The product shape

Track A is not linear (no "chapter 1, chapter 2"). The learner picks a **topic** (a category or subset of the words) and learns a small lesson from it. Duolingo is the main inspiration for how learning feels; the difference is that the learner chooses the topic instead of following a fixed path.

The principle behind the lesson size: **a few words learned properly, every day, beat many words once.** Five words a day is real progress if repeated; twenty-five in one day followed by nothing is not. So even a lesson of one word must be taught properly.

## 3. Decisions

### 3.1 Agreed

| # | Decision |
|---|---|
| L1 | The learner chooses a topic or category to learn from, within the words and content collected so far, in their chosen language. |
| L2 | A lesson teaches a small number of words: **about 5 by default, varying by topic within a predetermined range** (the range is open, O2). |
| L3 | Every word in a lesson is taught properly, however few words there are. |
| L4 | **Learn** (new words) and **Review** (earlier words) become separate sub-menus inside Track A. The built TA-3 loop becomes the review path. |
| L5 | While learning, the learner sees a dismissible reminder that Review exists. |
| L6 | **No runtime GenAI** for choosing or suggesting topics. Topics are prepared in advance. (The first idea was to use GenAI.) |
| L7 | A beginner sees a short "start here" list of about 5 suggestions, in the spirit of "introduce yourself", "places" and "ordering food". |
| L8 | Content may be small at first. What matters is a **template for topics** that lets content be added over time. |
| L9 | V1 is **desktop-first, with keybindings in both Track A and Track B**. Mobile and responsive design come later. |

### 3.2 Proposed

| # | Proposal |
|---|---|
| P1 | **Lesson flow, no AI needed:** see the word (script, meaning, audio and sentence later) → recognise it among options from the same topic → type it from memory → repeat misses until correct → a short recap of the whole lesson → only then schedule it for review. |
| P2 | **Choosing:** a list of topics plus a search box over topic titles, tags and word meanings. It will not understand unusual requests ("words for my sister's wedding in Mexico"); that would need on-demand AI, a possible later "request a topic" job that runs in the background. |
| P3 | **A topic is data,** owned by `Content` and read through a public function: id, language, title, one-line description, a starter flag, tags and an ordered list of lessons, each a list of word IDs. Phrases or sentences can be added to a lesson later without changing the shape. |
| P4 | **Review reminder:** a plain count ("7 words are due") with a link, in the tone rule of [`track_a_v1.md`](track_a_v1.md) §1.3 (no guilt, no streak language). |
| P5 | **Progress** counts words learned. No daily quota and no streak loss. |
| P6 | Focus Tracks (goals) become a way of ordering or recommending topics, not a second thing to choose. |

### 3.3 Open

| # | Question | Needed before |
|---|---|---|
| O1 | **Words only or phrases too?** Beginner topics like "introduce yourself" need words the V1 pool does not teach (`yo`, `me`, `de`). Words-only topics (food, family, places, body) work now; situational ones need authored phrases or sentences. | TA-9 content |
| O2 | The allowed lesson-size range. Working suggestion: 4 to 8. | TA-9 |
| O3 | **Where topics come from.** Options: (a) tags already in the dictionary data, cheap but probably patchy; (b) hand-curated, reliable but slow; (c) drafted once by an offline AI job and approved by a person. This needs a count from the real word list first: how many of the 2,000 words carry usable topic tags. | TA-9 content |
| O4 | What "properly" requires inside a lesson: how many correct answers per word, and whether a word may be skipped if the learner already knows it. | TA-9 |
| O5 | Whether Track A's rating still uses reaction time. The blueprint calls Track A untimed, and how reflex timing becomes a rating is the open O5 in [`track_a_v1.md`](track_a_v1.md) §7. TA-3 built a timing rule anyway; keep it, change it or drop it for Learn and Review. | TA-10 |
| O6 | The desktop-only hard block with notice ([`track_a_v1.md`](track_a_v1.md) §1.3). L9 says desktop-first; whether to also block mobile is not decided, and TA-3 has no block. Track B's Stage 7 plans an OS-keyboard path on mobile; that is for Track B's owner to confirm. | Before release |
| O7 | When Track A adopts the Arena key-mapper (L9): inside TA-9's typing step, or as its own stage after. | TA-9 |
| O8 | The count of words that need topic data and the time to author them, measured, not guessed. | TA-9 |

## 4. What changes in what is built

| Part | Today | Becomes |
|---|---|---|
| Session endpoint (mixed due and new) | One queue | Review: due words only. Learn: the lessons of a chosen topic |
| "I know this one / Show me" per new word | Per word, inside the queue | Revisited under O4 |
| Answer endpoint, retry guard, FSRS scheduling, progress tables | Built | Reused as they are |
| Content public interface | Words and languages | Adds topics (P3) |
| Study screen | One screen | Review screen kept; new Learn screens and a topic list |

## 5. Proposed stages

Not added to the ladder yet; they need a decision on the open items first.

| Stage | Builds | Question it answers | Exit test |
|---|---|---|---|
| TA-9 | Topic data, the topic list and the lesson flow (P1) | Can a learner pick a topic, learn its first lesson properly in one sitting, and recall the words correctly the next day? | A seeded learner completes a lesson; its words are scheduled; a second day's review shows them due; a few real testers are asked about next-day recall |
| TA-10 | The Learn / Review menus and the reminder (L4, L5) | Does the learner find Review from inside Learn without it interrupting the lesson? | The reminder shows the due count and can be dismissed; the lesson is not interrupted |

## 6. What this changes elsewhere

For whoever next edits those docs; they were not changed in this commit.

- [`track_a_v1.md`](track_a_v1.md) §2 lists A3 (dual-coded learn batches) as done in TA-3. It is not; TA-3 built the review loop.
- Its §1.3 Platform row ("hard block") and O7 in §9.2 are answered in part by L9 and O6 above.
- The [Track A ladder](../../Implementation/Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md) lists TA-5 as in progress; TA-9 and TA-10 would come first.
- [`out-of-scope-for-v1/track-a.md`](../../Foundational/out-of-scope-for-v1/track-a.md) says answers use the OS keyboard until Track A gets keybindings (L9).
- The folder indexes (`Proposal/README.md`, `track-a-v1/README.md`) do not yet list this doc or `picture_match.md`.

## 7. Axiom checks

- **Axiom 1 (learning utility):** the test is next-day recall of a lesson's words. If lessons do not beat the current queue on that, the lesson flow is cut or reworked.
- **Axiom 3 (distinct identity):** choosing your own topic, typed recall and keybindings are the points of difference from Duolingo; picture-choice and short lessons are not.
- **Axiom 4 (scope):** content stays small and the topic template is built first (L8). Phrases, pictures and open-ended requests are later.

## 8. Known risks

- Topic data may be thin; O3 and O8 settle this.
- Words-only topics cannot teach situations that need function words (O1).
- A word taught properly takes longer per word, so lesson length has to feel fine to a real learner; only real testers can tell.
