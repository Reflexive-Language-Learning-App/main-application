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
    // Both origins run on a self-signed cert covering app.reflexive.local
    // and api.reflexive.local (scripts/run-cross-site-dev.sh / the CI job
    // generate it fresh each run) — a real cert isn't the point here.
    // What Stage 2 needs proven is the Secure + SameSite=None cookie
    // surviving a genuinely cross-site round trip, which cert *trust* has
    // no bearing on; using mkcert instead would only add a second moving
    // part (installing a CA into three browsers' trust stores) without
    // changing what this suite actually verifies.
    ignoreHTTPSErrors: true,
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
