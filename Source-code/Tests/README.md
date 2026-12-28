# Tests Readme

- **[Backend](Backend/)** — `pytest` + `httpx`, run against the FastAPI app in [`../Backend`](../Backend/).
- **[Frontend](Frontend/)** — `Vitest` + `@vue/test-utils`, run against the Vue app in [`../Frontend`](../Frontend/).
- **[E2E](E2E/)** — `Playwright`, two suites with separate configs:
  - `playwright.config.ts` — cross-site session cookie round trip (real backend, two HTTPS origins). `npm run test:e2e`.
  - `playwright.mobile.config.ts` — Settings mobile layout: no sideways scroll, 44px tap targets, no iOS focus-zoom, desktop sidebar unchanged. Starts Vite itself and stubs the API. `npm run test:e2e:mobile`.

The [Stage 3 acceptance record](../../Documentation/Implementation/arena-stage3-acceptance.md) covers backend seed, quality, snapshot, effort and batch checks. The frontend suite includes Arena engine and sprint tests. See the [backend guide](../Backend/extra_content/ARENA_STAGE3.md) for setup. Fixture tests and real-pool acceptance are separate checks.

## Reflex Arena verification

The [Stage 4 record](../../Documentation/Implementation/arena-stage4-acceptance.md) distinguishes fixture tests, real-pool validation, manual checks and pending Neon acceptance. The isolated run passed 199 backend tests and 459 frontend tests.

From `Source-code/Backend`, activate the virtual environment. Keep `DATABASE_URL` pointed at development. Create a separate test database once on the same server and set `TEST_DATABASE_URL` in `.env` using `.env.example` as a guide. Use your own role, password and port. Native PostgreSQL commonly uses 5432 and the project Docker service uses 5433. CI creates `arena_test` automatically.

Shell variables override the file. In CMD, clear a stale override with `set "TEST_DATABASE_URL="`. The fixture requires distinct database names. It creates missing tables but does not migrate existing ones.

For routine tests run

```cmd
python -m pytest -c pyproject.toml ../Tests/Backend -q
```

For migration verification only, open a separate CMD window in the same directory and activate the virtual environment. Set `DATABASE_URL` in that window to your disposable test URL. Confirm the target before upgrading. Close the window before running pytest so the development setting is restored. Only run the downgrade and second upgrade on a disposable Stage 4 database at revision `7e19b27dc401`.

```cmd
alembic heads
alembic upgrade head
alembic current
alembic downgrade -1
alembic upgrade head
alembic check
```

From `Source-code/Frontend` in a Git checkout, run `npm ci`, `npm run test:unit` and `npm run build`. For the accepted dataset, use the [snapshot verifier](../Backend/extra_content/ARENA_STAGE3.md) without `--apply`.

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

## Track A reliability

See the [regression matrix](track-a-reliability.md). Run against a separate,
empty PostgreSQL test database. An existing metadata-only test database
from before TA-3.5E needs a fresh disposable database or the new schema.
`create_all` does not alter existing tables. Never point pytest at learner data.
The isolated migration and concurrency cases need permission to create
temporary schemas in the test database.
