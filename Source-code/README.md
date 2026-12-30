# Source Code Readme

See the [implementation index](../Documentation/Implementation/README.md) and [Arena acceptance record](../Documentation/Implementation/arena-acceptance.md).

- **[Backend](Backend/)** — FastAPI modular monolith, split by domain module, vertical slices within each module.
- **[Frontend](Frontend/)** — Vue 3 + Vite SPA/PWA.
- **[Tests](Tests/README.md)** — pytest, Vitest and Playwright.

Arena uses frozen Spanish batches. Follow the [local setup order](Backend/extra_content/CONTENT_PIPELINE.md) and [V2 preview](Backend/extra_content/ARENA_V2.md). [Hosted deployment](../Documentation/Implementation/arena-deployment.md) is the next acceptance gate.
