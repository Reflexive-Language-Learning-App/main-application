# Track A — Superseded Material (Archive)

> **What this is:** `Documentation/Proposal/track-a/` (four docs: a discovery proposal, a function-oriented design analysis, a V1-wide implementation proposal, and an index README) was retired once [`track_a_v1.md`](track_a_v1.md) became the current, self-contained Track A proposal. Its own README had already flagged it as superseded and "kept for reference and may be removed after review." This doc is that review: almost everything in those four files is now stated more precisely in `track_a_v1.md`'s own sections and decision register, so it was deleted rather than carried forward wholesale. What follows is the part that wasn't duplicated — either because another doc in this repo still cites it, or because it's rationale that doesn't survive being flattened into a decision table. **Nothing here is a decision.** If this doc and `track_a_v1.md` ever disagree, `track_a_v1.md` wins.

---

## 1. The one load-bearing fact: Track C's V1 scope

[`../README.md`](../README.md) (this folder's parent index) says Track C (`Social`) has no proposal of its own beyond a feature table that used to live in `track-a/implementation_proposal.md` — an accident of which document happened to hold the V1-wide scope table, not a sign Track C belongs under Track A. That table is reproduced here so the claim stays true:

| Track | Module | Features | V1 intent |
| :--- | :--- | :--- | :--- |
| C — Accounts and social | `Identity`, `Social` | C1 Accounts, C2 Leaderboards, C3 Public decks | C1 (email/password) is shipped. C2 is delivered by Reflex Arena's own Stage 5. C3 (public decks) arrives alongside Track A's Lyric Lab (TA-6/TA-7 territory) |

If Track C ever gets its own proposal doc, this table should move there and this row can be deleted.

---

## 2. Why the decisions in `track_a_v1.md` landed where they did

The retired function-oriented design doc ran a structured-analysis pass (DFDs, functional decomposition, a data dictionary, cohesion/coupling grading) specifically to answer one question: *which Track A ↔ Track B data flows have to be function calls, and which risk becoming two modules silently sharing a table?* That analysis is why `track_a_v1.md` §6–§7 state the module-boundary rule and the six flows as flatly as they do. The short version, kept here because the reasoning has value even though the conclusion is now just a settled line in `track_a_v1.md`:

- **Inside Track A**, the eight exercise processes (A1–A8) are functionally cohesive — each does one named thing, and they pass word-ID lists, language codes, and raw answer strings between them. That's what `architecture.md`'s vertical-slice rule asks for, and it held up under a dedicated check.
- **At the Track A ↔ Track B boundary**, the risk was *common coupling*: two modules reading and writing the same `user_word_progress` rows instead of calling each other's public functions. The sharpest case was Track B writing FSRS state that Track A's `py-fsrs` wrapper is supposed to own exclusively.
- **The answer, confirmed by actually walking Track B's V1 scope against the six flows:** nothing crosses the boundary in V1 at all (Track B's V1 has no FSRS write-back, no Closed pool, no struggling detection), so the boundary is empty and the coupling risk can't materialize yet. All six flows, once they do exist, can be plain function calls — nothing *forces* shared-table access. What actually matters for V1 is that Track B's Stage 4 choice of how it stores the per-word sprint log (JSONB vs. a child table) determines whether the *later* flows are cheap or expensive to build — not a Track A decision, but one Track A has a stake in.

The original doc's nine findings (F1–F9, gaps like "no word ↔ sentence link" and "two schemas disagree on the word-ID basis") and ten open questions (O1–O10) are not reproduced here: every one of them was either resolved and is now in `track_a_v1.md`'s §9 decision register, or is still open and is already listed there under its owning stage. There is no open item in the retired doc that `track_a_v1.md` doesn't already carry.

---

## 3. Discovery-conversation color not carried into the V1 doc

`track_a_v1.md` keeps the substance of the original discovery conversation (hard constraints, tone, target user) but dropped some of the narrative color along the way. None of this is a decision or a blocker — it's context for anyone who wants to know *why* the tone and visual direction landed where they did:

- **Reference points, explicitly named during discovery:** Apple's industrial hardware design was cited as the admired bar — less for the aesthetics than for the reassurance that "it will not fail at an important moment" (with Apple's software quality noted as the weaker half of that comparison). Debian Linux was cited for a different reason entirely: not polish, but rock-solid, low-drama reliability where the OS mostly disappears and just does its job. Duolingo's re-engagement mechanics (streak-guilt, the mascot "begging" users back) were the explicitly rejected reference point — the source of the no-streak-guilt, no-loss-framing rule that *did* make it into `track_a_v1.md` §1.3.
- **Working design-language candidate:** "Warm Editorial Immersion" — proposed during discovery as a name for the visual direction, explicitly flagged as untested and meant to be validated by trial and error against real content rather than assumed correct up front. Worth knowing if that phrase resurfaces in a design review and nobody remembers where it came from.
- **Maintenance burden, one year out:** answered plainly as "the author and the Track B collaborator, specifically" — not a wider team. Relevant context for how much tooling/process overhead is worth investing in now versus later.
- **Stance on tempting out-of-scope features:** not a hard no across the board — the discovery answer was that it depends on how much time buffer exists once the committed list is built and tested. Added if there's room; a hard no otherwise. (Distinct from the *intentional* cuts in `track_a_v1.md` §1.4, which are cut regardless of time remaining.)

---

## 4. What was not kept, and why that's fine

The retired V1-wide implementation proposal's own stage ladder, "what changed since the origin draft" table, and falsifiable-question framing are not reproduced here — `track_a_v1.md` §3 and §8 are later, more carefully reconciled versions of the same material (same lane structure, same TA-1–TA-8 stages, same firmness labels), so keeping both would just invite them to drift apart. Likewise the retired discovery doc's Section 3 "questions answered so far" index and its Layer 2–4 question-by-question transcript (Q28–Q62) are not reproduced: every settled answer that still matters is already folded into `track_a_v1.md` §1 as a flat rule, and the one item that was still genuinely open — Q39, "the biggest hesitation before committing" — is already carried forward in `track_a_v1.md` §9.2's "Discovery items" row, so it isn't orphaned by this deletion.
