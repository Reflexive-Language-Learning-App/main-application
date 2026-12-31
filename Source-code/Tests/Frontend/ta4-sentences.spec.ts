import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import SentencePractice from "@/views/immersion/SentencePractice.vue";
import { sentenceRequest, type Practice } from "@/lib/api/sentences";

vi.mock("@/lib/api/sentences", () => ({ sentenceRequest: vi.fn(), syncGuest: vi.fn() }));
enableAutoUnmount(afterEach);
afterEach(() => {
  vi.resetAllMocks();
  vi.restoreAllMocks();
  document.body.replaceChildren();
});

function practice(popup: boolean): Practice {
  return {
    eligible: 1, available: 1, due: 0, preferences: { quiet: !popup, unrestricted: false },
    attempt: {
      token: "one", mode: "cloze", translation: "I want to drink water today.",
      chunks: [], prompt: "Hoy ___ beber agua.", infinitive: "querer", popup, result: null,
      notes: [
        { key: "when", topic: "When", term: "hoy", meaning: "today", due: false, completed: 2, total: 8 },
        { key: "cook", topic: "Cooking", term: "beber", meaning: "to drink", due: true, completed: 8, total: 8 },
      ],
    },
  };
}

it("keeps both recommendations and focuses Cloze after silencing the popup", async () => {
  const show = vi.fn();
  // jsdom does not implement native modal presentation.
  const original = Object.getOwnPropertyDescriptor(HTMLDialogElement.prototype, "showModal");
  Object.defineProperty(HTMLDialogElement.prototype, "showModal", { configurable: true, value: show });
  try {
    vi.mocked(sentenceRequest).mockResolvedValueOnce(practice(true)).mockResolvedValueOnce(practice(false));
    const view = mount(SentencePractice, { attachTo: document.body });
    await flushPromises();
    expect(show).toHaveBeenCalledOnce();
    expect(view.get("dialog").text()).toContain("Cooking");
    await view.get("dialog input").setValue(true);
    await view.get("dialog button:last-of-type").trigger("click");
    await flushPromises();
    expect(sentenceRequest).toHaveBeenLastCalledWith(expect.objectContaining({
      action: "continue", token: "one", preferences: { quiet: true, unrestricted: false },
    }));
    expect(view.find("dialog").exists()).toBe(false);
    expect(document.activeElement).toBe(view.get('input[aria-label="Missing verb"]').element);
    const note = view.get("aside");
    expect(note.text()).toContain("Do You Know?");
    expect(note.text()).toContain("2 of 8 studied (25%)");
    expect(note.text()).toContain("due for review");
    const [learn, review] = note.findAll("button");
    await learn.trigger("click");
    await review.trigger("click");
    expect(view.emitted("prepare")).toEqual([["when"], ["review"]]);
  } finally {
    if (original) Object.defineProperty(HTMLDialogElement.prototype, "showModal", original);
    else Reflect.deleteProperty(HTMLDialogElement.prototype, "showModal");
  }
});

it("locks both modes and offers Review when all eligible words become due", async () => {
  vi.mocked(sentenceRequest).mockResolvedValueOnce({ ...practice(false), eligible: 0, due: 1, attempt: null });
  const view = mount(SentencePractice);
  await flushPromises();
  expect(view.findAll("button.primary:disabled").map(b => b.text())).toEqual(["Jumbler", "Cloze"]);
  await view.get("button.secondary:not(:disabled)").trigger("click");
  expect(view.emitted("prepare")).toEqual([["review"]]);
});
