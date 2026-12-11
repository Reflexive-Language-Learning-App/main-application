import { expect, test, type Page } from "@playwright/test";

/**
 * Falsifiable question (AGENTS.md): is every Settings page usable on a
 * phone — nothing wider than the screen, every tap target at least 44px
 * (Apple HIG minimum), no field that makes iOS Safari zoom on focus, and
 * the page's own content visible on the first screen rather than pushed
 * below a stacked nav — while the desktop sidebar layout stays as it was?
 *
 * The backend is stubbed: the only call that matters is the session
 * check behind the auth guard, answered as a signed-in user.
 */

const STUB_API_ORIGIN = "http://localhost:8000";
const ROUTES = [
  "account",
  "security",
  "notifications",
  "privacy",
  "appearance",
  "about",
  "about/acknowledgements",
];
// Narrowest common phone (iPhone SE 1st gen / small Android) up to a
// current mid-size phone.
const PHONE_WIDTHS = [320, 375, 390];
const MIN_TAP = 44;

async function signedIn(page: Page) {
  await page.route(`${STUB_API_ORIGIN}/**`, (route) => {
    if (route.request().url().endsWith("/api/identity/session")) {
      return route.fulfill({ json: { email: "learner@example.com", transport: "cookie" } });
    }
    return route.fulfill({ json: {} });
  });
}

async function open(page: Page, path: string) {
  await page.goto(`/app/settings/${path}`);
  await expect(page.getByRole("navigation", { name: "Settings sections" })).toBeVisible();
  await page.waitForLoadState("networkidle");
}

/** Every visible control smaller than MIN_TAP in either dimension. A
 * checkbox/radio inside a <label> is measured by the label, its real
 * tap area. */
function undersizedTargets(page: Page, min: number) {
  return page.evaluate((min) => {
    const out: string[] = [];
    for (const el of document.querySelectorAll<HTMLElement>(
      "a, button, input, select, textarea, [role=button]",
    )) {
      const own = el.getBoundingClientRect();
      if (!own.width || !own.height) continue;
      const input = el as HTMLInputElement;
      const label = el.closest("label");
      const box =
        (input.type === "checkbox" || input.type === "radio") && label
          ? label.getBoundingClientRect()
          : own;
      if (box.width < min - 0.5 || box.height < min - 0.5) {
        const text = (el.innerText || input.name || input.type || "").trim().slice(0, 30);
        out.push(`${el.tagName} "${text}" ${Math.round(box.width)}x${Math.round(box.height)}`);
      }
    }
    return out;
  }, min);
}

test.describe("Settings on a phone", () => {
  test.beforeEach(({ isMobile }) => {
    test.skip(!isMobile, "phone-only checks");
  });

  for (const width of PHONE_WIDTHS) {
    for (const path of ROUTES) {
      test(`${path} @ ${width}px fits, has 44px targets, and shows content on screen one`, async ({
        page,
      }) => {
        await page.setViewportSize({ width, height: 740 });
        await signedIn(page);
        await open(page, path);

        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        expect(overflow, "page scrolls sideways").toBe(0);

        expect(await undersizedTargets(page, MIN_TAP)).toEqual([]);

        // The section content must start in the top half of the first
        // screen, not below a full-height stacked nav (it used to start
        // at ~380px of 740).
        const nav = page.getByRole("navigation", { name: "Settings sections" });
        const contentTop = await nav.evaluate(
          (el) => el.nextElementSibling!.getBoundingClientRect().top,
        );
        expect(contentTop).toBeLessThan(740 / 2);
      });
    }
  }

  test("fields are at least 16px so iOS Safari doesn't zoom on focus", async ({ page }) => {
    await signedIn(page);
    for (const path of ["security", "appearance", "privacy"]) {
      await open(page, path);
      const sizes = await page
        .locator("input:not([type=checkbox]):not([type=radio]), select, textarea")
        .evaluateAll((els) =>
          els.filter((e) => e.getClientRects().length).map((e) => parseFloat(getComputedStyle(e).fontSize)),
        );
      for (const size of sizes) expect(size, `${path} field font-size`).toBeGreaterThanOrEqual(16);
    }
  });

  test("the active tab is scrolled into view in the tab strip", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 740 });
    await signedIn(page);
    // "About" is the last tab, off-screen to the right at 320px unless
    // the strip scrolls to it.
    await open(page, "about");
    const nav = page.getByRole("navigation", { name: "Settings sections" });
    const active = nav.locator("[aria-current='page']");
    await expect(active).toHaveText("About");
    const [navBox, tabBox] = await Promise.all([nav.boundingBox(), active.boundingBox()]);
    expect(tabBox!.x).toBeGreaterThanOrEqual(navBox!.x - 1);
    expect(tabBox!.x + tabBox!.width).toBeLessThanOrEqual(navBox!.x + navBox!.width + 1);
  });
});

test.describe("Settings on desktop", () => {
  test.beforeEach(({ isMobile }) => {
    test.skip(isMobile, "desktop-only checks");
  });

  test("keeps the sidebar beside the content and the compact control size", async ({ page }) => {
    await signedIn(page);
    await open(page, "security");

    const nav = page.getByRole("navigation", { name: "Settings sections" });
    const navBox = (await nav.boundingBox())!;
    const contentLeft = await nav.evaluate(
      (el) => el.nextElementSibling!.getBoundingClientRect().left,
    );
    expect(navBox.x + navBox.width).toBeLessThanOrEqual(contentLeft + 1);

    // Touch sizing must not leak onto a mouse-driven layout.
    const fieldSize = await page
      .locator("input[type=password]")
      .first()
      .evaluate((e) => parseFloat(getComputedStyle(e).fontSize));
    expect(fieldSize).toBe(14);
  });
});
