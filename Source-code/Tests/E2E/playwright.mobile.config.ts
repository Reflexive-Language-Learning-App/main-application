import { defineConfig, devices } from "@playwright/test";

/**
 * Settings mobile-layout suite — separate from `playwright.config.ts` on
 * purpose. That config proves a cross-site cookie round trip and needs
 * two HTTPS origins, a real backend and Postgres. This one only checks
 * layout, so it needs none of that: Playwright starts the Vite dev
 * server itself and each test stubs the backend's API (see
 * `mobile/settings-mobile.spec.ts`), which keeps it fast enough to run on
 * any frontend change.
 *
 * Run: `npm run test:e2e:mobile` (from Source-code/Tests/E2E).
 */
const PORT = Number(process.env.MOBILE_E2E_PORT ?? 5174);
// Never actually reached: every request to it is intercepted by the spec.
const STUB_API_ORIGIN = "http://localhost:8000";

export default defineConfig({
  testDir: "./mobile",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI
    ? [["junit", { outputFile: "e2e-mobile-report.xml" }], ["list"]]
    : "list",

  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },

  webServer: {
    command: `npm run dev -- --port ${PORT} --strictPort`,
    cwd: "../../Frontend",
    url: `http://localhost:${PORT}`,
    reuseExistingServer: !process.env.CI,
    env: { VITE_API_BASE_URL: STUB_API_ORIGIN },
    timeout: 60_000,
  },

  // Touch devices get `pointer: coarse`, which is what the 44px / 16px
  // rules key off. "webkit" is Apple's engine built for Linux, not
  // Safari itself (same caveat as playwright.config.ts).
  projects: [
    { name: "mobile-chromium", use: { ...devices["Pixel 7"] } },
    { name: "mobile-webkit", use: { ...devices["iPhone 13"] } },
    { name: "desktop-chromium", use: { ...devices["Desktop Chrome"] } },
  ],
});
