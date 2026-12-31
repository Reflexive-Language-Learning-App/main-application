import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import { readPreferences, sentenceRequest } from "@/lib/api/sentences";
import LanguageView from "@/views/settings/LanguageView.vue";

vi.mock("@/lib/api/sentences", () => ({
  syncGuest: vi.fn(), readPreferences: vi.fn(), sentenceRequest: vi.fn(),
}));
enableAutoUnmount(afterEach);
afterEach(() => vi.resetAllMocks());

it("shows Spanish and saves both flags without starting practice", async () => {
  vi.mocked(readPreferences).mockResolvedValue({ quiet: true, unrestricted: false });
  const view = mount(LanguageView);
  await flushPromises();
  expect(view.findAll("select")[0].findAll("option").map(x => x.text())).toEqual(["Spanish"]);
  expect(readPreferences).toHaveBeenCalledWith("es");
  expect(sentenceRequest).not.toHaveBeenCalled();
  const prefs = { quiet: true, unrestricted: true };
  vi.mocked(sentenceRequest).mockResolvedValue({ preferences: prefs });
  await view.findAll("input")[1].setValue(true);
  await flushPromises();
  expect(sentenceRequest).toHaveBeenCalledWith({ action: "save", language: "es", preferences: prefs });
  expect(view.text()).toContain("Saved to your account");
});

it("restores the saved toggle and reports an unsuccessful change", async () => {
  vi.mocked(readPreferences).mockResolvedValue({ quiet: false, unrestricted: false });
  vi.mocked(sentenceRequest).mockRejectedValue(new Error("offline"));
  const view = mount(LanguageView);
  await flushPromises();
  await view.get("input").setValue(true);
  await flushPromises();
  expect(view.get("input").element.checked).toBe(false);
  expect(view.get('[role="alert"]').text()).toContain("Couldn’t save");
});
