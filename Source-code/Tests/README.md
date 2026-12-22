# Tests Readme

- **[Backend](Backend/)** — `pytest` + `httpx`, run against the FastAPI app in [`../Backend`](../Backend/).
- **[Frontend](Frontend/)** — `Vitest` + `@vue/test-utils`, run against the Vue app in [`../Frontend`](../Frontend/).
- **[E2E](E2E/)** — `Playwright`, two suites with separate configs:
  - `playwright.config.ts` — cross-site session cookie round trip (real backend, two HTTPS origins). `npm run test:e2e`.
  - `playwright.mobile.config.ts` — Settings mobile layout: no sideways scroll, 44px tap targets, no iOS focus-zoom, desktop sidebar unchanged. Starts Vite itself and stubs the API. `npm run test:e2e:mobile`.

The [Stage 3 acceptance record](../../Documentation/Implementation/arena-stage3-acceptance.md) covers backend seed, quality, snapshot, effort and batch checks. The frontend suite includes Arena engine and sprint tests. See the [backend guide](../Backend/ARENA_STAGE3.md) for setup. Fixture tests and real-pool acceptance are separate checks.

## Reflex Arena verification

The [Stage 4 record](../../Documentation/Implementation/arena-stage4-acceptance.md) distinguishes fixture tests, real-pool validation, manual checks and pending Neon acceptance. The isolated run passed 199 backend tests and 459 frontend tests.

From `Source-code/Backend`, activate the environment and verify that both `DATABASE_URL` and `TEST_DATABASE_URL` point to a disposable local test database before running migrations or pytest. Run the rollback check only if the current head is the Stage 4 revision.

```cmd
alembic heads
alembic upgrade head
alembic current
alembic downgrade -1
alembic upgrade head
alembic check
python -m pytest -c pyproject.toml ../Tests/Backend -q
```

From `Source-code/Frontend` in a Git checkout, run `npm ci`, `npm run test:unit` and `npm run build`. For the accepted dataset, use the [snapshot verifier](../Backend/ARENA_STAGE3.md) without `--apply`.

The opt-in Arena test creates an account and a saved run. Use an authorized, seeded test environment. Start the frontend and backend separately, set `FRONTEND_ORIGIN` to the test frontend and confirm that it targets the test API. From `Source-code/Tests/E2E` in CMD run

```cmd
npm ci
npx playwright install chromium
set "ARENA_E2E=1"
npx playwright test tests/arena-session.spec.ts --project=chromium
set "ARENA_E2E="
```

Confirm a pass, since a skipped test provides no deployment evidence. Check forged submissions and concurrent retries separately.

Per [Axiom 5](../../Documentation/Foundational/project_axioms.md), changes to automation test code always require explicit developer sign-off before being made — this applies from the first test onward. These two smoke tests were added as scaffolding alongside the rest of `Source-code/`; treat any further change to them, or any new test, as needing the same sign-off before it's made.
