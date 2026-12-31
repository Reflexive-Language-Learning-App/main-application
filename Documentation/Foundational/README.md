# Foundational

Permanent, settled knowledge: what the project is, how it is meant to be built, and why. This is the **past, kept because it still matters**. Nothing here is a plan.

| Doc | Status | Holds |
|---|---|---|
| [`project_axioms.md`](project_axioms.md) | Locked | The six core axioms every feature, design, and build decision is checked against. |
| [`architecture.md`](architecture.md) | Decided, pre-implementation | System shape: modular-monolith backend with function-oriented vertical slices, request/response + internal event-driven data flow, and Vue 3 Composition API SPA/PWA frontend. |
| [`tech_stack.md`](tech_stack.md) | Decided, pre-implementation | Concrete V1 stack: Vue 3 + Vite PWA frontend, Python/FastAPI backend, Neon Postgres + Local Docker Postgres 18, Neon Auth, Cloudflare R2, and `pytest`/`Vitest`/`Playwright` testing stack. |
| [`initial Idea.md`](initial%20Idea.md) | Origin draft — not locked | The original concept blueprint: product vision and feature breakdown. Kept as the project's starting point, but its schema and several feature details are still under review and must pass through [`../Proposal/`](../Proposal/README.md) before being treated as settled. |
| [`design-notes.md`](design-notes.md) | Settled, per-slice | Decisions-and-why graduated here from `Implementation/` as each slice ships: Identity & Auth, and Track A TA-1 to TA-3.5. |
| [learning-integrity.md](learning-integrity.md) | TA-3 evidence limits | What an answer, timing signal and progress row can establish. |
| [`out-of-scope-for-v1/`](out-of-scope-for-v1/README.md) | Settled compromises | Scope and decision normalization made to ship V1, indexed per topic. |

**Rules for this folder**

- Describes only what's settled. A plan, idea, or anything still "under review" belongs in [`../Proposal/`](../Proposal/README.md), not here — the origin blueprint above is the one exception, kept for history rather than as a settled spec.
- `project_axioms.md` can only change through the amendment protocol it defines; every other doc here changes only via explicit developer review.
- Prefer a pointer to the relevant doc or future code over repeating it. Name the thing; don't restate it.
- Work graduates here from [`../Implementation/`](../Implementation/README.md) when it ships: keep the decisions and why, drop the build detail.
- If a doc here and the actual build ever disagree, the build wins — fix this file in the same change.
