# Source Code Readme

See the [implementation index](../Documentation/Implementation/README.md) and [Spanish pilot acceptance](../Documentation/Implementation/arena-stage3-acceptance.md).

- **[Backend](Backend/)** — FastAPI modular monolith, split by domain module, vertical slices within each module.
- **[Frontend](Frontend/)** — Vue 3 + Vite SPA/PWA.
- **[Tests](Tests/README.md)** — pytest, Vitest and Playwright.

The Arena UI now loads frozen Spanish batches from the backend. Follow the [seed guide](Backend/extra_content/ARENA_STAGE3.md) and [Stage 4 verification record](../Documentation/Implementation/arena-stage4-acceptance.md). Recheck the baseline before Stage 4.5. Deployment follows quality review.
