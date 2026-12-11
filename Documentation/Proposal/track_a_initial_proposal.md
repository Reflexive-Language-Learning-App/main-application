# Track A — Initial Design Discovery Proposal

> **Status:** Draft (Discovery in progress — Layers 0–4 settled, Layers 5–6 open)
> **Owner:** Track A lead (this document's author); Track B owned separately by project collaborator
> **Related Docs:** `Documentation/Foundational/initial Idea.md`, `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/tech_stack.md`
> **Provenance note:** Sections 1–2 are synthesized from Layers 0–1 of a 6-layer UI/UX discovery conversation (object's job → real need → user's state → honest tone → hard constraints → visual vocabulary → attention). Sections 5–7 (appended in a later pass) cover Layers 2–4 the same way. Nothing here should be read as covering Layers 5–6 — those remain open in Section 4 and have not been decided yet. This is an incremental doc: earlier sections are not rewritten as later layers settle, only appended to.

---

## 1. What Track A Is For

Track A is where learning actually happens. It is both a means and, potentially, an end in itself: in the immediate term it exists to take a user from "unknown word" through structured exercise to short-horizon recall (the explicit target is retention across roughly 1–2 days), and in doing so it generates the per-word struggle signal — FSRS state, accuracy, timing — that Track A's sibling, the Reflex Arena (Track B), depends on to exist at all. There is no external source for that signal: a user cannot learn in Duolingo or any other app and bring that mastery data into this system, so some functioning version of Track A is structurally unavoidable, not a nice-to-have placed ahead of Track B for polish reasons.

The relationship is explicitly asymmetric and intentional: Track A should be good enough that *nothing feels missing*, so that Track B — the project's actual differentiating, spotlight feature — can shine without being undermined by a hollow foundation underneath it. Track A is the purpose-built tool for learning the language itself; Track B is a narrower, specialized instrument (fast recall and typing speed) that depends on Track A having already done its job. Long-term sustained recall and habit-forming mechanics are explicitly Track B's responsibility, not Track A's — Track A's job stops at reliable short-horizon encoding and exercise.

**Interaction philosophy:** the interface should reinforce and guide the user toward the one thing they're there to do — learn — rather than toward engagement mechanics for their own sake. Within a Track A session, distractions should be actively minimized (the design should encourage DND / reduced notifications while a session is active); stats, metrics, and progress dashboards live *outside* the Track A screen, not inside it, so the learning surface itself stays uncluttered.

**v1 scope decision:** functional over polished, explicitly. The author has no formal UI/UX, product design, or responsive design background, and v1 is being built accordingly — a hybrid approach, borrowing the right shape for each exercise type (flashcard-style batches where that fits, a language-exchange-notebook feel where reading/annotation fits) rather than inventing a unified novel interaction model. The risk of v1 reading as derivative of existing tools (Lute, LingQ, etc.) is explicitly accepted for now; distinctiveness and polish are deferred to a post-v1 pass.

**Addendum — structure confirmed against `initial Idea.md` (locked source of truth):** an early framing pass described Track A loosely as "chapter 0, chapter 1, and onwards," which reads as a linear curriculum. That is explicitly **not** the model. `initial Idea.md`'s A2 spec locks Track A to **Goal-Based Focus Tracks** (*Core Survival*, *Fluency & News*, *Culture & Media*, *Mastery & Native Speed*) assembled per-session by the FSRS Smart Queue (40% due reviews + 30% slow Reflex Arena words + 30% fresh discovery) — explicitly replacing "rigid linear trees." A new user starting with zero vocabulary is still the correct assumption (nothing here changes that), but the session that serves them is queue-built, not chapter-numbered. This is a correction, not a new decision — it reaffirms a locked spec against a looser earlier description.

---

## 2. Scope, Team, and Constraints

**Ownership split:** the project is split by mutual agreement — Track B (Reflex Arena) is the collaborator's domain, Track A is this author's. The collaborator originated the overall product idea; implementation specifics of Track A are left to the author's judgment, including UI/UX decisions the collaborator may consider under-polished for v1. This is accepted up front as a tradeoff: UI/UX can be revised later, but the backend/data layer should be built solid enough in v1 that it does not need structural changes afterward. Working relationship between the two is healthy — frequent discussion and compromise, not a source of friction.

**Licensing:** intended to be open source, on the reasoning that a good open language-learning tool improves the ecosystem. Apache 2.0 is the current leaning. This is not finalized — final licensing stance is explicitly left open pending the collaborator's input, since the original product idea is his.

**Timeline:** hard MVP deadline is 20 days starting from the completion of identity/auth, not 20 days total minus auth — auth was its own budgeted slice (3 days planned, 4 actual, the extra day due to an unplanned Safari third-party-cookie compatibility fix) and graduated out of `Implementation/` on 2026-12-11, now recorded in `Foundational/design-notes.md`. The 20-day MVP clock for Track A starts from that date. Development is AI-assisted, which is treated as partially offsetting the tight window but not eliminating the need for ruthless scope discipline against the full 20 days.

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
- **Layer 2 — Who's using this, and what's their state of mind:** Questions 28–32, 34–36, 38, 40–42, 44 answered; Q39 explicitly deferred (not researched this pass). See Section 5.
- **Layer 3 — Honest emotional register:** Questions 45–49 answered (several as "undecided, pending collaborator" or "needs building to verify," which are real answers, not gaps). See Section 6.
- **Layer 4 — Hard constraints:** Questions 50–62 answered. See Section 7.
- Tentative Layer 2 confirmations from the original pass (Q33 desktop-only, Q37 no-guilt tone, Q43 comparison point = Duolingo) are now superseded by the explicit answers in Section 5/7 and don't need separate tracking.

---

## 4. Open Questions — To Revisit Later

Everything below is unanswered and intentionally deferred. Layers 2–4 (Questions 28–62) are answered — see Section 5 (Layer 2), Section 6 (Layer 3), and Section 7 (Layer 4) — except **Q39**, carried forward below as still genuinely open. Grouped by layer, in the original dependency order.

### Layer 2 — carried forward, unresolved
39. What's their single biggest hesitation right before committing to a full session versus bailing early? *(Explicitly deferred by the author — "a web search can do a better job of answering than anything I could come up with" — and not yet researched. Distinct from Q36/abandonment, which Section 5 does answer.)*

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

## 5. Layer 2 — Who's Using This, and What's Their State of Mind (Settled)

**Primary user (Q28):** not a casual, quick-lookup user — that persona is already well served by ChatGPT/Claude/general LLMs and is explicitly not who Track A is for. The actual target is someone with sustained resolve: going-abroad/travel motivation, genuine long-term interest, or a student using Track A as a second reinforcing source alongside classroom instruction. This matters for later layers (particularly Layer 6 friction/onboarding questions): Track A does not need to win over a two-minute drop-in user, because the target user already arrives with commitment.

**Emotional state on open (Q29):** curious and relaxed is the default assumption, not tired. Obligation is acknowledged as a real factor for some sessions but is explicitly not the design target.

**What happened right before opening (Q30):** varies by streak/metrics state, but the tone in response to that is a deliberate "gentle friend," never a nagging one — consistent with the no-guilt-copy rule in Section 2.

**Prior knowledge (Q31):** a new user is assumed to know nothing at the start. (Originally framed as "chapter 0, chapter 1" — see the Section 1 addendum: the actual mechanism is the FSRS Smart Queue's fresh-discovery slice, not a literal chapter number.)

**First session vs. hundredth (Q32):** yes, these should differ — specifically via milestone celebration for sustained engagement. Must stay non-manipulative, gentle congratulations rather than guilt or pressure; exact copy/trigger thresholds deferred to implementation time.

**Desktop-only environment (Q34, confirmed explicitly, formerly tentative):** confirmed — mobile is restricted for v1 as a **hard block with a notice**, not a soft "best on desktop" banner that still lets someone proceed.

**Public visibility of studying (Q35):** largely a non-issue — content is general, all-ages, so there's nothing sensitive about being seen using it.

**Reason for session abandonment (Q36) — author's initial guess plus verified research:** author's guesses were real-world interruptions, insufficient reward, clunky UI/UX, unappealing color scheme. Verified against external research ([DevTechnosys](https://devtechnosys.com/insights/language-learning-app-retention/)): the fuller, evidenced list is fading motivation after initial novelty, repetitive/unchallenging drills, generic one-size content, no visible sense of progress, lessons that feel like chores, "false progress" (metrics rising without real retention), recognition-only exercises inflating accuracy without building recall, guilt-based re-engagement messaging, and notification fatigue. The two not in the author's own guess but most relevant to Track A specifically: **false progress** and **recognition-only practice** — both bear directly on whether exercises actually build recall, which is the stated bar for "done enough that Track B can shine" (Section 2).

**Mid-exercise resume (Q38):** explicitly out of scope for v1, and not merely deferred for time — rejected on design grounds. Resuming mid-exercise would decouple a session from its pacing/context, which the author considers undesirable independent of the deadline.

**Secondary users excluded (Q40):** v1 is not designed for near-zero-commitment or absolute-beginner "spoon-fed" users; the product requires some sustained effort. Any future simplification for that audience should be opt-in, not a redesign of the default experience — and should explicitly avoid a "designed for kids" feel.

**Trust/distrust (Q41):** AI involvement in the app is not treated as inherently suspect. The trust factors that actually matter are the ordinary ones — UI/UX quality, stability, reliability — not whether generation is AI-assisted.

**Cost of being wrong (Q42):** accepted as inherent to learning; mistakes happen, and v1 deadline pressure does not get traded against trying to eliminate every content error pre-launch (see Section 7, Q52, for the actual QA mitigation in place).

**Moment of self-initiated return (Q44):** not tied to a specific named trigger; the stated target is that UX is intuitive/instinctive enough that return visits don't require active thought or tolerance of a bad experience.

**Still open — Q39 (biggest hesitation before committing):** explicitly deferred by the author to future research rather than answered here; distinct from Q36 and not yet resolved. Carried forward in Section 4.

---

## 6. Layer 3 — Honest Emotional Register (Settled)

**Experience-vs-marketing match (Q45):** genuinely undecided at this stage — no marketing copy or polished build exists yet to check tone against.

**Where Track A asks for trust before giving value (Q46):** undecided; explicitly flagged as needing the Track B collaborator's sign-off before settling.

**Smallest true landing-page line (Q47), draft:** *"Track A is the standard learning mode — you learn your language here. Then Track B does the rest: active recall, timed sprints, multimodal exercises (post-v1), and more. My team and I are excited for potential users to give us a chance."* Kept as a working draft, not final copy — worth revisiting for the same reason flagged in Section 1: it reads as slightly underselling Track A relative to Track B.

**What a skeptical, design-literate user might flag (Q48):** author has no direct experience with projects that use dark patterns, so no specific prediction offered. Left genuinely open rather than guessed at.

**Loss-framing (Q49):** the design intent is that any loss shown is presented honestly as what it is — a loss of progress — with no guilt-tripping or manipulative framing. The author is explicit that this intent needs to be built and actually tested before trusting that it lands the way it's meant to; stated as a real answer with a self-aware caveat, not a settled guarantee.

---

## 7. Layer 4 — Hard Constraints Before Any Visual Choice (Settled)

**Mobile restriction (Q50):** hard block with a notice for v1 (confirmed above in Section 5, Q34 — not a soft banner).

**Accessibility (Q51):** acknowledged as a key factor in principle, but explicitly out of v1 scope — not enough time to handle it properly within the deadline. Flagged honestly as a gap, not glossed over.

**Legal/compliance on synthesized content (Q52):** no formal compliance research done; the actual mitigation in place is manual human review — the author and collaborator can cross-check content in roughly 4 languages themselves, plus a fifth via a friend of the collaborator who knows Spanish, so review coverage is informal but real, not zero.

**Buildable solo in the time remaining (Q53):** leaning off-the-shelf (shadcn-vue/Reka UI) for now rather than custom interaction work; a tester will review the result, and further custom work gets prioritized afterward based on v1 scope, not built speculatively upfront.

**Data model lock-in (Q54):** not locked yet — explicitly waiting on the Track B collaborator's sign-off before treating anything beyond `initial Idea.md`'s schema as settled. This is the same seam flagged in Section 2 (the Track A ↔ Track B data contract).

**Data privacy (Q55):** out of v1 scope, pushed to v2 — but not treated as "bare minimum" by default; reasonable baseline choices will still be made, same stance as the auth work already shipped, just not a dedicated privacy feature set yet.

**Maintenance burden a year out (Q56):** the author and the Track B collaborator, specifically — not a wider team.

**Dev-time content (Q57):** placeholder content until backend, frontend, DB, and tests are complete; real content (generated or not) fills in after that, in phases.

**Worst-case resilience (Q58):** Track A's v1 backend APIs are not planned to depend on live LLM availability as a hard runtime dependency — this follows `initial Idea.md`'s own architecture, where GenAI is isolated to specific async jobs behind a swappable `LLM_PROVIDER` adapter, not the main request path. So "LLM API down" is a lower-priority failure mode for v1's core loop than it would be in an LLM-dependent design.

**Existing design system to build within (Q59):** none — the current scaffolding exists for auth purposes only and is not a styling precedent. Track A's visual identity is built from scratch, for its own purpose.

**Tempting out-of-scope features (Q60):** not a hard rule either way — depends on how much time buffer exists once the core list is implemented and tested. Added if there's room; a hard no otherwise.

**English-only scope and layout (Q61):** explicitly not treated as license to hardcode single-language assumptions into layout or architecture. English-only for v1 content does not mean the system is tightly coupled to one language — scalability to other languages later remains a design constraint even though it isn't exercised yet.

**Device/connection floor (Q62):** target **Baseline Widely Available (~ES2023)** as the safe cross-browser JS build target (`es2022`/`es2023` in Vite/esbuild), matching the evergreen-browser baseline used across Chrome, Edge, Firefox, and Safari. This conclusion assumes Track A is accessed as an ordinary browser-hosted web app (current stack: Vercel-hosted frontend, no native-webview wrapper like Tauri/Electron in the plan) — worth re-confirming if a desktop-wrapped build is ever added later, since that would reintroduce native-webview-specific constraints (e.g., WebKitGTK codec gaps) that don't apply to a plain web app.

---
