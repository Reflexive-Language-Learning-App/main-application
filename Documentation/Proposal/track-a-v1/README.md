# Track A (Immersion) — V1

The current, self-contained proposal for Track A (the `Immersion` module). It restates the Track A material that exists elsewhere in the repo, corrects what later decisions overtook, and adds the decisions made for Stages TA-1 and TA-2. It does not depend on any other Track A document.

| Doc | Kind | Holds |
| :--- | :--- | :--- |
| [`track_a_v1.md`](track_a_v1.md) | Feature proposal | Purpose and constraints, V1 scope for A1–A8, how a session is built, the V1 data model, the six Track A ↔ Reflex Arena flows, the TA-1 to TA-8 stage ladder, the decision register (settled / open by stage), and known limitations |
| [`track_a_superseded_material.md`](track_a_superseded_material.md) | Archive | Whatever still had value from the retired `Proposal/track-a/` folder (deleted once this doc landed): the Track C scope note nothing else in the repo carries, and the design-rationale trail (discovery-conversation color, the function-oriented analysis's data-flow diagrams and open-question trail) behind decisions `track_a_v1.md` now states flatly. Carries no decisions of its own |
| [`Track A — TA-1 Implementation Reference.md`](Track%20A%20%E2%80%94%20TA-1%20Implementation%20Reference.md) | Engineering reference | Directly-verified implementation detail for Stage TA-1 (`review.py`, `queue.py`, `answer_rules.py`): exact `py-fsrs` 6.3.4 behavior, the quota tie-break and `quota_fresh` bugs found by running the algorithm, and Python/JS grading parity, each tagged by how it was checked |

Stages TA-1 and TA-2 are specified for building in [`../../Implementation/Track A — Initial Implementation, Core Loop.md`](../../Implementation/Track%20A%20%E2%80%94%20Initial%20Implementation%2C%20Core%20Loop.md). Track B (Reflex Arena) is specified in [`../reflex_arena.md`](../reflex_arena.md); where the two tracks meet, this proposal links to it rather than repeating it. TA-2 can use the [approved Content contract](../../Implementation/arena-stage3-acceptance.md) once the migration is on the working branch.
