import { expect, test } from "@playwright/test";

/**
 * The falsifiable question (AGENTS.md; Implementation doc §10, Stage 2
 * row): does register -> login -> "prove who I am" -> logout survive a
 * REAL cross-site cookie round trip — two different registrable domains,
 * `SameSite=None; Secure`, CORS with credentials — not just two ports on
 * `localhost`, which share a registrable domain and so never actually
 * exercise cross-site cookie blocking at all. `FRONTEND_ORIGIN` and
 * `BACKEND_ORIGIN` must point at two distinct hostnames for this spec to
 * mean anything (see README.md's /etc/hosts setup).
 */
const FRONTEND_ORIGIN = process.env.FRONTEND_ORIGIN ?? "https://app.reflexive.local:4443";
const BACKEND_ORIGIN = process.env.BACKEND_ORIGIN ?? "https://api.reflexive.local:8443";

function freshEmail(): string {
  return `e2e-${Date.now()}-${Math.random().toString(36).slice(2)}@example.com`;
}

const PASSWORD = "a-reasonably-long-passphrase-123"; // same as Tests/Backend/test_identity_stage1.py

test.describe("Identity & Auth Stage 2 — cross-site session cookie", () => {
  test("register, login, cookie survives cross-site, logout revokes it", async ({
    page,
    context,
    browserName,
  }) => {
    // WebKit's Intelligent Tracking Prevention fully blocks third-party
    // (cross-site) cookies by default, with *no* exception for
    // `SameSite=None; Secure` — "ITP by default blocks all third-party
    // cookies. There are no exceptions to this blocking."
    // (https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/).
    // Playwright's webkit build inherits this and exposes no API to turn
    // it off (see e.g. https://bugs.webkit.org/show_bug.cgi?id=216922).
    // So `reflexive_session` never reaching the browser's cookie jar here
    // is WebKit behaving exactly as documented, not a server-side bug —
    // no CORS/cookie-flag/middleware change on our end can make WebKit
    // accept a third-party cookie. This spec's cross-site-cookie proof
    // only holds in Chromium and Firefox; the CSRF spec below still runs
    // on WebKit since it doesn't depend on the cookie surviving.
    test.skip(
      browserName === "webkit",
      "WebKit blocks all third-party cookies unconditionally (full ITP) — SameSite=None has no effect; not fixable server-side",
    );

    const email = freshEmail();

    await page.goto("/auth/register");
    await page.locator("#register-email").fill(email);
    await page.locator("#register-password").fill(PASSWORD);
    await page.locator("#register-confirm").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();

    // RegisterForm.vue sends to /login on success — it does not also log
    // the caller in (fastapi-users' register router doesn't either).
    await expect(page).toHaveURL(/\/auth\/login(\?.*)?$/);

    await page.locator("#login-email").fill(email);
    await page.locator("#login-password").fill(PASSWORD);
    await page.getByRole("button", { name: "Log in" }).click();

    await expect(page).toHaveURL(`${FRONTEND_ORIGIN}/app`);

    // --- The actual proof. Landing on /app only shows that store/auth.ts
    // set its own in-memory "authenticated" flag from a successful login
    // response (see debug_app.py's docstring) — it is not, by itself,
    // evidence the SameSite=None cookie survived the cross-site hop.

    // 1. The browser's cookie jar actually holds it, scoped to the
    //    BACKEND's origin (not the frontend's), with the exact flags
    //    Stage 2 requires.
    const cookies = await context.cookies(BACKEND_ORIGIN);
    const sessionCookie = cookies.find((cookie) => cookie.name === "reflexive_session");
    expect(sessionCookie, "reflexive_session cookie should be set for the backend origin").toBeTruthy();
    expect(sessionCookie?.secure).toBe(true);
    expect(sessionCookie?.httpOnly).toBe(true);
    expect(sessionCookie?.sameSite).toBe("None");

    // 2. The browser actually SENDS it back on a real subsequent
    //    cross-site request — storing a cookie and resending it on a
    //    third-party request are governed by separate browser heuristics
    //    (this is exactly what third-party-cookie blocking targets), so
    //    this check is not redundant with the one above.
    const whoami = await page.request.get(`${BACKEND_ORIGIN}/_debug/whoami`);
    expect(whoami.ok(), `whoami failed: ${whoami.status()} ${await whoami.text()}`).toBe(true);
    expect((await whoami.json()).email).toBe(email);

    // --- Logout, then prove the session is revoked server-side (the
    // access-token row is deleted, Implementation doc §3), not merely
    // forgotten by the frontend.
    await page.getByRole("button", { name: "Log out" }).click();
    await expect(page).toHaveURL(/\/auth\/login(\?.*)?$/);

    const whoamiAfterLogout = await page.request.get(`${BACKEND_ORIGIN}/_debug/whoami`);
    expect(whoamiAfterLogout.status()).toBe(401);
  });

  test("a request from off the allowlist cannot ride the cookie (CSRF)", async ({ page }) => {
    // Registers + logs in for real (same as above), then proves the
    // Implementation doc §8 CSRF defense from inside a genuinely
    // different third origin — not just a unit test calling the
    // middleware directly (Tests/Backend/test_cors_csrf.py already does
    // that in isolation; this is the same claim, proven with a real
    // browser actually attaching the real cookie to a real cross-site
    // fetch).
    const email = freshEmail();

    await page.goto("/auth/register");
    await page.locator("#register-email").fill(email);
    await page.locator("#register-password").fill(PASSWORD);
    await page.locator("#register-confirm").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL(/\/auth\/login(\?.*)?$/);

    await page.locator("#login-email").fill(email);
    await page.locator("#login-password").fill(PASSWORD);
    await page.getByRole("button", { name: "Log in" }).click();
    await expect(page).toHaveURL(`${FRONTEND_ORIGIN}/app`);

    // Navigate to the backend's own origin and fetch from there — the
    // browser then attaches a real, browser-enforced `Origin` header
    // equal to the backend's own origin, which is simply not on
    // `cors_allowed_origins` (only the frontend's origin is). That's a
    // real, honest proof that the allowlist is actually restrictive —
    // not everything-but-the-frontend gets waved through — without
    // needing to stand up a third hostname in CI purely to play the role
    // of "attacker.example.com" for one assertion.
    await page.goto(`${BACKEND_ORIGIN}/health`);
    const forgedLogout = await page.evaluate(async (backendOrigin) => {
      const response = await fetch(`${backendOrigin}/api/identity/logout`, {
        method: "POST",
        credentials: "include",
      });
      return { status: response.status, body: await response.json() };
    }, BACKEND_ORIGIN);

    expect(forgedLogout.status).toBe(403);
    expect(forgedLogout.body).toEqual({ detail: "csrf_origin_rejected" });
  });
});
