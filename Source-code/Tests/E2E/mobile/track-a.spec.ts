import { expect, test, type Page } from "@playwright/test";

async function learner(page: Page, continuing = true) {
  const state = { expired: false, offline: false, starts: 0 };
  await page.route("https://fonts.**", route => route.abort());
  await page.route("http://localhost:8000/api/**", route => {
    const path = new URL(route.request().url()).pathname;
    if (state.expired) return route.fulfill({ status: 401, json: {} });
    if (path.endsWith("/session/cookie-probe")) return route.fulfill({ json: { cookies_work: true } });
    if (path.endsWith("/identity/users/me")) return route.fulfill({ json: { id: "test-learner" } });
    if (path.endsWith("/identity/session")) return route.fulfill({ json: { email: "one@example.org", transport: "cookie" } });
    if (path.endsWith("/learn")) return route.fulfill({ json: {
      ready: true, language: "es", languages: ["es"], continuing: continuing ? ["common"] : [],
      due: 0, paused: 0, introduced: 0, next_due: "2030-01-01T12:00:00Z",
      topics: [{key:"common", title:"Most common words", total:1, remaining:1, path:[], terms:[], starter:false}],
    }});
    if (path.endsWith("/common")) {
      if (state.offline) return route.abort();
      return route.fulfill({ json: { phase:"recall", token:"test-step", prompt:"house", size:1, remaining:1 } });
    }
    if (path.endsWith("/immersion/session")) return route.fulfill({ json: { items: [] } });
    if (path.includes("/sprints") && route.request().method() === "POST") state.starts++;
    return route.fulfill({ json: {} });
  });
  return state;
}

test("Resume, reload, history, logo and narrow landscape", async ({ page }) => {
  await learner(page);
  await page.setViewportSize({width: 667, height: 375});
  await page.goto("/app/study?resume=1");
  const input = page.getByLabel("Spanish answer");
  await input.fill("cas");
  await page.reload();
  await expect(input).toHaveValue("cas");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.goBack();
  await expect(page.locator(".common")).toBeVisible();
  await page.goForward();
  await expect(input).toHaveValue("cas");
  await page.locator('header a[href="/app"]').first().click();
  await expect(page).toHaveURL(/\/app$/);
  expect(await page.evaluate(() => history.state.back)).toBeNull();
});

test("shortcuts fall back safely and Arena does not start a sprint", async ({page}) => {
  const state = await learner(page, false);
  for (const shortcut of ["resume", "library"]) {
    await page.goto("/app/study?" + shortcut + "=1");
    await expect(page.locator(".common")).toBeVisible();
    await expect(page).toHaveURL(/\/app\/study$/);
  }
  await page.goto("/app/study?view=review");
  await expect(page.getByText(/Next review/)).toBeVisible();
  await page.goto("/app/arena");
  await expect(page.locator("main")).toContainText("Reflex Arena");
  expect(state.starts).toBe(0);
  await page.goBack();
  await expect(page).toHaveURL(/\/app$/);
});

for (const same of [true, false]) {
  test("interruption then expiry and " + (same ? "same account" : "account change"), async ({page}) => {
    const state = await learner(page);
    await page.goto("/app/study?topic=common");
    const input = page.getByLabel("Spanish answer");
    await input.fill("casa");
    state.offline = true;
    await page.locator("form button.primary").click();
    await expect(page.getByRole("alert")).toBeVisible();
    state.offline = false;
    await page.evaluate(() => window.dispatchEvent(new Event("online")));
    await expect(input).toHaveValue("casa");
    state.expired = true;
    await page.locator("form button.primary").click();
    await expect(page.getByText(/session expired/i)).toBeVisible();
    state.expired = false;
    await page.locator("#login-email").fill(same ? "one@example.org" : "two@example.org");
    await page.locator("#login-password").fill("fixture-only");
    await page.getByRole("button", {name:"Log in"}).click();
    await expect(input).toHaveValue(same ? "casa" : "");
  });
}

test("Spanish dead key, composition, paste and on-screen input", async ({page}) => {
  await learner(page);
  await page.goto("/app/study?topic=common");
  const input = page.getByLabel("Spanish answer");
  await input.focus();
  await page.keyboard.press("Quote");
  await page.keyboard.press("a");
  await expect(input).toHaveValue("á");
  expect(await input.evaluate(el => el.dispatchEvent(new KeyboardEvent("keydown",
    {key:"a",code:"KeyA",isComposing:true,bubbles:true,cancelable:true})))).toBe(true);
  await input.dispatchEvent("paste");
  await page.keyboard.insertText("ño");
  await page.getByRole("button", {name:"ü",exact:true}).click();
  await expect(input).toHaveValue("áñoü");
});
