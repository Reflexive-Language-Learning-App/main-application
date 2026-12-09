import { defineConfig, devices } from "@playwright/test";

/**
 * Identity & Auth Stage 2. Both origins are expected to already be
 * running (CI starts them as separate steps; `scripts/run-cross-site-dev.sh`
 * does the same locally) — this config does not use `webServer` to start
 * them itself, since both need a real TLS cert bound to a specific
 * hostname before Playwright ever opens a page, which is setup work that
 * belongs in a shell script, not inline here.
 */
const FRONTEND_ORIGIN = process.env.FRONTEND_ORIGIN ?? "https://app.reflexive.local:4443";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["junit", { outputFile: "e2e-report.xml" }], ["list"]] : "list",

  use: {
    baseURL: FRONTEND_ORIGIN,
    trace: "retain-on-failure",
    video: "retain-on-failure",
  },

  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    // Playwright's "webkit" is Apple's WebKit engine, built for Linux CI —
    // genuinely useful for catching WebKit-specific cookie/storage
    // behavior (Safari's ITP heritage lives in this engine), but it is
    // not Safari itself and shouldn't be reported to anyone as "tested in
    // Safari". See README.md.
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
  ],
});
