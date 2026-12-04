# Source Code Readme

No shipped feature exists yet — see [`Documentation/Implementation/README.md`](../Documentation/Implementation/README.md) for the (currently empty) build ladder. The structure below is initial scaffolding laid out against the now-settled stack in [`Documentation/Foundational/tech_stack.md`](../Documentation/Foundational/tech_stack.md) and [`Documentation/Foundational/architecture.md`](../Documentation/Foundational/architecture.md).

- **[Backend](Backend/)** — FastAPI modular monolith, split by domain module, vertical slices within each module.
- **[Frontend](Frontend/)** — Vue 3 + Vite SPA/PWA.
- **[Tests](Tests/)** — `pytest` (backend), `Vitest` (frontend unit), `Playwright` (E2E, not yet scaffolded).

Per [Axiom 4](../Documentation/Foundational/project_axioms.md), this scaffolding is not a feature — no vertical slice is implemented inside any module yet. Per [Axiom 6](../Documentation/Foundational/project_axioms.md), run the baseline health checks in `Tests/` before building on top of this.
