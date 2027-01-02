import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import { readPreferences, sentenceRequest } from "@/lib/api/sentences";
import LanguageView from "@/views/settings/LanguageView.vue";

vi.mock("@/lib/api/sentences", () => ({
  syncGuest: vi.fn(), readPreferences: vi.fn(), sentenceRequest: vi.fn(),
}));
enableAutoUnmount(afterEach);
afterEach(() => vi.resetAllMocks());

it("opts in without changing locks or preparation and restores the switch on failure", async () => {
  const original = { quiet: true, unrestricted: false };
  vi.mocked(readPreferences).mockResolvedValue(original);
  const view = mount(LanguageView);
  await flushPromises();
  const toggle = view.get<HTMLInputElement>('[role="switch"]');
  expect(toggle.element.checked).toBe(false);
  const saved = { ...original, experimental: true };
  vi.mocked(sentenceRequest).mockResolvedValueOnce({ preferences: saved });
  await toggle.setValue(true);
  await flushPromises();
  expect(sentenceRequest).toHaveBeenCalledWith({action: "save", language:"es", preferences: saved});
  expect(toggle.element.checked).toBe(true);
  vi.mocked(sentenceRequest).mockRejectedValueOnce(new Error("offline"));
  await toggle.setValue(false);
  await flushPromises();
  expect(toggle.element.checked).toBe(true);
  expect(view.get('[role="alert"]').text()).toContain("Couldn’t save");
});
