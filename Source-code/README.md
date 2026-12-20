# Source Code Readme

See the [implementation index](../Documentation/Implementation/README.md) and [Spanish pilot acceptance](../Documentation/Implementation/arena-stage3-acceptance.md).

- **[Backend](Backend/)** — FastAPI modular monolith, split by domain module, vertical slices within each module.
- **[Frontend](Frontend/)** — Vue 3 + Vite SPA/PWA.
- **[Tests](Tests/README.md)** — pytest, Vitest and Playwright.

The [Spanish seed and import guide](Backend/ARENA_STAGE3.md) covers the shared vocabulary and Ranked snapshot. Stage 4 will connect server sessions to the fixture-based Arena UI. Recheck the baseline before new work.
