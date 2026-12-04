# Backend Readme

FastAPI modular monolith. One process, one deploy; internally split by domain module (`Identity`, `Immersion`, `ReflexArena`, `Social`, `Content`), each organized as function-oriented vertical slices. See [`Documentation/Foundational/architecture.md`](../../Documentation/Foundational/architecture.md) for the full rationale and [`Documentation/Foundational/tech_stack.md`](../../Documentation/Foundational/tech_stack.md) for the concrete dependency choices.

```
app/
  core/           settings and other cross-cutting, non-domain code
  modules/
    identity/       accounts, auth, guest-mode, profiles
    immersion/       vocabulary, FSRS queue, Lyric/Text Lab, cloze reader
    reflex_arena/    sprint config, server-side scoring/anti-cheat, arithmetic mode
    social/          leaderboards, public decks, upvotes
    content/         shared vocab/sentence/media data, async GenAI jobs
  main.py          wires the module routers together
```

Each `modules/<name>/routes.py` is currently an empty `APIRouter()` stub — no vertical slice (endpoint + validation + logic + query, together) has been implemented in any module yet. `GET /health` is the only real endpoint, used as the Axiom 6 baseline check.

Before adding a slice: confirm `Tests/Backend` passes (`pytest`), per [Axiom 6](../../Documentation/Foundational/project_axioms.md). Several decisions that shape this layer are still open — see [`Documentation/Proposal/pre_implementation_decisions.md`](../../Documentation/Proposal/pre_implementation_decisions.md) (scoring wire contract, anti-cheat timing, connection pooling, job idempotency) — resolve the relevant item before building the slice that depends on it.
