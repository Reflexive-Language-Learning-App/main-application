# Tests Readme

- **[Backend](Backend/)** — `pytest` + `httpx`, run against the FastAPI app in [`../Backend`](../Backend/).
- **[Frontend](Frontend/)** — `Vitest` + `@vue/test-utils`, run against the Vue app in [`../Frontend`](../Frontend/).
- **[E2E](E2E/)** — `Playwright`, two suites with separate configs:
  - `playwright.config.ts` — cross-site session cookie round trip (real backend, two HTTPS origins). `npm run test:e2e`.
  - `playwright.mobile.config.ts` — Settings mobile layout: no sideways scroll, 44px tap targets, no iOS focus-zoom, desktop sidebar unchanged. Starts Vite itself and stubs the API. `npm run test:e2e:mobile`.

Both suites currently hold one smoke test each (`test_health.py`, `App.spec.ts`) that only checks the app wires together — the Axiom 6 baseline, not feature coverage. No feature test exists yet.

Per [Axiom 5](../../Documentation/Foundational/project_axioms.md), changes to automation test code always require explicit developer sign-off before being made — this applies from the first test onward. These two smoke tests were added as scaffolding alongside the rest of `Source-code/`; treat any further change to them, or any new test, as needing the same sign-off before it's made.
