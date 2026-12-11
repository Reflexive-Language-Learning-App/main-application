# Track A — Initial Design Discovery Proposal

> **Status:** Draft (Discovery in progress — Layers 0–1 settled, Layers 2–6 open)
> **Owner:** Track A lead (this document's author); Track B owned separately by project collaborator
> **Related Docs:** `Documentation/Foundational/initial Idea.md`, `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/tech_stack.md`
> **Provenance note:** Sections 1–3 below are synthesized directly from a layered UI/UX discovery conversation (Layers 0 and 1 of a 6-layer dependency stack: object's job → real need → user's state → honest tone → hard constraints → visual vocabulary → attention). Nothing here should be read as covering Layers 2–6 — those are listed as open in Section 5 and have not been decided yet.

---

## 1. What Track A Is For

Track A is where learning actually happens. It is both a means and, potentially, an end in itself: in the immediate term it exists to take a user from "unknown word" through structured exercise to short-horizon recall (the explicit target is retention across roughly 1–2 days), and in doing so it generates the per-word struggle signal — FSRS state, accuracy, timing — that Track A's sibling, the Reflex Arena (Track B), depends on to exist at all. There is no external source for that signal: a user cannot learn in Duolingo or any other app and bring that mastery data into this system, so some functioning version of Track A is structurally unavoidable, not a nice-to-have placed ahead of Track B for polish reasons.

The relationship is explicitly asymmetric and intentional: Track A should be good enough that *nothing feels missing*, so that Track B — the project's actual differentiating, spotlight feature — can shine without being undermined by a hollow foundation underneath it. Track A is the purpose-built tool for learning the language itself; Track B is a narrower, specialized instrument (fast recall and typing speed) that depends on Track A having already done its job. Long-term sustained recall and habit-forming mechanics are explicitly Track B's responsibility, not Track A's — Track A's job stops at reliable short-horizon encoding and exercise.

**Interaction philosophy:** the interface should reinforce and guide the user toward the one thing they're there to do — learn — rather than toward engagement mechanics for their own sake. Within a Track A session, distractions should be actively minimized (the design should encourage DND / reduced notifications while a session is active); stats, metrics, and progress dashboards live *outside* the Track A screen, not inside it, so the learning surface itself stays uncluttered.

**v1 scope decision:** functional over polished, explicitly. The author has no formal UI/UX, product design, or responsive design background, and v1 is being built accordingly — a hybrid approach, borrowing the right shape for each exercise type (flashcard-style batches where that fits, a language-exchange-notebook feel where reading/annotation fits) rather than inventing a unified novel interaction model. The risk of v1 reading as derivative of existing tools (Lute, LingQ, etc.) is explicitly accepted for now; distinctiveness and polish are deferred to a post-v1 pass.

---

## 2. Scope, Team, and Constraints

**Ownership split:** the project is split by mutual agreement — Track B (Reflex Arena) is the collaborator's domain, Track A is this author's. The collaborator originated the overall product idea; implementation specifics of Track A are left to the author's judgment, including UI/UX decisions the collaborator may consider under-polished for v1. This is accepted up front as a tradeoff: UI/UX can be revised later, but the backend/data layer should be built solid enough in v1 that it does not need structural changes afterward. Working relationship between the two is healthy — frequent discussion and compromise, not a source of friction.

**Licensing:** intended to be open source, on the reasoning that a good open language-learning tool improves the ecosystem. Apache 2.0 is the current leaning. This is not finalized — final licensing stance is explicitly left open pending the collaborator's input, since the original product idea is his.

**Timeline:** hard MVP deadline is 20 days from the start of implementation. Roughly 4 days have already been spent on identity/auth (budgeted at 3, actual 4, due to an unplanned Safari third-party-cookie compatibility fix). Development is AI-assisted, which is treated as partially offsetting the tight window but not eliminating the need for ruthless scope discipline against the remaining ~16 days.

**Reference points — what's admired and what's explicitly rejected:**
- Admired: Apple's industrial hardware design, specifically its attention to detail and the reassurance/trust it produces — the sense that it will not fail at an important moment (software quality is noted as weaker, with security/safety as a grudging exception). Debian Linux is admired for a different reason: not polish, but rock-solid, low-drama reliability where the OS mostly disappears and does its job.
- Explicitly rejected: Duolingo's re-engagement mechanics — streak-guilt, the mascot "begging" users back after a break — described as manipulative design that guilt-trips users for having a life outside the app. Track A's notifications, empty states, and error states should not use loss-framing, guilt copy, or manufactured urgency, as a hard rule rather than a stylistic preference.

**Working design-language candidate:** "Warm Editorial Immersion," proposed but not yet validated — to be tested on a trial-and-error basis for fit against the app's actual content and the reliability-first tone above, rather than assumed correct in advance.

**Definition of done (qualitative, not yet locked to a metric):** Track A is done for v1 when it's good enough that Track B can genuinely shine because of it. This is currently a feeling, not a pinned-down acceptance criterion — deliberately left open rather than forced into a premature number.

**Known seam requiring explicit agreement with the collaborator:** the exact data contract between Track A and Track B — which fields Track B reads from Track A's output (at minimum FSRS due/stability state; possibly also raw accuracy and average reflex time per word, per the `user_word_progress` schema in `initial Idea.md`). This should be nailed down and treated as frozen before UI work on either side depends on it, since a later schema change would touch both tracks.

---

## 3. Discovery Questions Answered So Far (Index Only)

The following questions have been answered in the discovery conversation and should **not** be re-asked. Full detail is in Sections 1–2 above.

- **Layer 0 — Object's job:** Questions 1–8 (all answered)
- **Layer 1 — Real need behind the brief:** Questions 9–27 (all answered)
- **Tentatively informed, not yet explicitly confirmed** (inferred from Layer 1 answers 15, 16, 27 — flag for a quick explicit confirm, not a full re-ask): Layer 2 Q33 (environment is desktop-only for v1), Q37 (failure-state tone follows the no-guilt-copy rule), Q43 (comparison point is explicitly Duolingo)

---

## 4. Open Questions — To Revisit Later

Everything below is unanswered and intentionally deferred. Grouped by layer, in the original dependency order (don't skip ahead to Layer 5 before 2–4 are settled).

### Layer 2 — Who's using this, and what's their state of mind?
28. Who's the primary user in a specific recurring situation — not "language learners," but something like "someone who just watched a Spanish video and wants to look up three words from it"?
29. What's their emotional state the moment they open Track A — curious, obligated, tired, relaxed?
30. What just happened right before they opened it — Reflex Arena, outside the app entirely, a notification?
31. What do they already know about the words/text in front of them, and what are they actively trying to find out?
32. Is this their first session ever or their hundredth — should the UI differ meaningfully between those two?
34. *(covered — see tentative note above, confirm explicitly: desktop-only environment for v1)*
35. Are they alone, or does being seen "studying" in public matter (relevant once mobile ships)?
36. What's the most common reason someone would abandon a reading/exercise session partway through?
38. If interrupted and they come back later, does Track A need to remember exactly where they left off mid-exercise?
39. What's their single biggest hesitation right before committing to a full session versus bailing early?
40. Are there secondary users this isn't designed for at all in v1 (absolute beginners with near-zero vocabulary) — is that an acceptable exclusion?
41. What does this user already trust (free, ad-free, synthesized content being good) and what do they have reason to distrust?
42. What's the cost to them personally if Track A gets something wrong — a bad definition, a confusing sentence, wasted time?
44. Is there a moment they'd open Track A completely on their own initiative, unprompted? What is it?

### Layer 3 — Honest emotional register
45. Does Track A's actual, unfiltered experience match whatever tone the eventual marketing/README implies?
46. Where, if anywhere, does Track A ask for trust (account, data, attention) before it's given value back?
47. What's the smallest true thing you could say about Track A on a landing page that would do more good than something more persuasive?
48. If a skeptical, design-literate user opened Track A, what might they flag as a trick or dark pattern?
49. Is anything here designed around loss-framing rather than genuine value, and is that an acceptable tradeoff either way?

### Layer 4 — Hard constraints before any visual choice
50. Mobile is restricted for now with "a notice or something" — is that a hard block or a soft "best on desktop, mobile coming soon" banner that still lets someone proceed? Not yet decided.
51. What accessibility requirements are non-negotiable for launch (contrast, keyboard nav, screen-reader support for a text-heavy tool)?
52. Any legal/compliance constraints on synthesized content (e.g., AI-content disclosure rules) that could conflict with the earlier decision not to label content as AI-generated?
53. What's actually buildable solo in the remaining ~16 days — does that cap custom interaction work versus leaning on off-the-shelf components (e.g., shadcn-vue/Reka UI)?
54. Anything about Track A's data model already locked in from the backend side beyond what's in `initial Idea.md`'s schema?
55. Data privacy constraints on what gets stored (reading history, saved words, generated content per user)?
56. Realistic maintenance burden — who's updating Track A's content pipeline a year from now if it's just the author?
57. What content populates the screen during development — real generated content or placeholder text?
58. Worst-case scenario Track A has to survive gracefully (LLM API down, bad generated sentence, huge pasted text)?
59. Existing components or design system already in the repo Track A must build within, or is it first to establish one?
60. What's explicitly out of scope for v1 that would be tempting to add anyway (speaking/writing practice, social features)?
61. Now that scope is English-only, does that simplify layout decisions (no RTL, no CJK line-breaking) worth locking in explicitly?
62. Realistic device/connection floor for an actual early user?

### Layer 5 — Visual and verbal vocabulary
63. What does "reading and learning a language" look, sound, and feel like in the real physical world, independent of any screen?
64. If Track A's identity were swapped for Lute's or LingQ's, would it still feel natural? (Acknowledged as acceptable for v1 — revisit post-v1.)
65. What's the one element to be bold about visually, and what stays quiet (the Lute-style color-coded word-status system is a candidate)?
66. What two or three visual/verbal cues should repeat throughout so Track A is recognizable without a logo?
67. What type scale and how many font weights does a text-heavy reading screen actually need?
68. Where does motion teach something versus just adding latency to something done hundreds of times?
69. Is content read once, referenced repeatedly, or skimmed under time pressure — does the typography plan reflect that?
70. What words would a learner themselves use ("looking up a word") versus internal system language ("updating term status")?
71. Does every label stay consistent through the flow (button text matches resulting state text)?
72. What should an empty state say on first launch?
73. What should an error state say when a generated sentence or definition fails?
74. Is there a real narrative/sequence to a session, or does the UI need to impose one?
75. What's the one thing on the main screen that should be noticed first — is anything currently competing with it?

### Layer 6 — Attention and measurement
76. Where do learners already show up unprompted, and does Track A's entry point build around that moment?
77. What's the smallest number of taps/clicks from "open Track A" to "start learning"?
78. Can any onboarding step be pre-filled or skipped with a sensible default?
79. Is there a single clear next action on the main screen, or could multiple things compete for attention?
80. What's the one objection to answer before it's asked (cost, AI-generated content, account requirement)?
81. Where does any future cost/signup requirement get revealed — upfront or hidden until invested?
82. What would actually be measured to know Track A is working?
83. Is there a real baseline (Lute, LingQ) being tested against, or just an assumption of being better?
84. If engagement metrics rose but retention didn't (the "false progress" trap), would that be caught, and still called a loss?
85. A year from now, what would make this specifically worth being proud of, independent of any metric?

---
