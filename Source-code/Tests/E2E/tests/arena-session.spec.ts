import { test, expect } from "@playwright/test";

test("Spanish sprint survives cross-site auth and matches independent scoring", async ({ page }) => {
  test.skip(process.env.ARENA_E2E !== "1", "Requires a seeded Spanish V1 test database");
  test.setTimeout(95000);
  const email = "arena-" + crypto.randomUUID() + "@example.com";
  const password = crypto.randomUUID() + "Ab1!";
  await page.goto("/auth/register");
  await page.locator("#register-email").fill(email);
  await page.locator("#register-password").fill(password);
  await page.locator("#register-confirm").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/auth\/login/);
  await page.locator("#login-email").fill(email);
  await page.locator("#login-password").fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page).toHaveURL(/\/app$/);
  await page.goto("/app/arena");
  const start = page.waitForResponse(r => r.url().endsWith("/sprints/start") && r.request().method() === "POST");
  await page.getByTestId("arena-start").click();
  const response = await start;
  expect(response.ok()).toBeTruthy();
  expect(new URL(response.url()).origin).not.toEqual(new URL(page.url()).origin);
  const batch = await response.json();
  const submitted = page.waitForResponse(r => r.url().endsWith(batch.session_id + "/submit")
    && r.request().method() === "POST", { timeout: 60000 });
  await expect(page.getByTestId("arena-prompt")).toBeVisible({ timeout: 15000 });
  const answer = (batch.words[0].accepted_answers as string[]).sort((a,b) => a.length - b.length)[0]!;
  let units = 0;
  for (const ch of answer.normalize("NFC").toLowerCase()) {
    if ("áéíóúü".includes(ch)) {
      await page.keyboard.press(ch === "ü" ? "Shift+Quote" : "Quote");
      units++;
    }
    await page.keyboard.press(ch === "ñ" ? "Semicolon" : "Key" + ch.normalize("NFD")[0]!.toUpperCase());
    units++;
  }
  await page.keyboard.press("Tab");
  const saved = await submitted;
  expect(saved.ok()).toBeTruthy();
  expect(await saved.json()).toMatchObject({ net_score: units, solved_units: units, words_solved: 1, skips: 1, mismatches: 0 });
  await expect(page.getByTestId("arena-net-score")).toHaveText(String(units));
  await expect(page.getByText(/server adjusted/i)).toHaveCount(0);
});
