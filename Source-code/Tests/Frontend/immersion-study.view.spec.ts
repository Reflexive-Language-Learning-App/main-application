import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as api from "@/lib/api/immersion";
import StudyView from "@/views/immersion/StudyView.vue";

vi.mock("@/lib/api/immersion");

const item: api.SessionItem = {
  word_id: "w1", kind: "new", prompt: "house", pos: "noun", hint: null, answer: "casa",
  reading: null, example_sentence: null, audio_url: null, image_url: null,
};
const ok: api.AnswerResult = { correct: true, rating: 3, answer: "casa", due: new Date().toISOString() };

async function open() {
  const view = mount(StudyView);
  await flushPromises();
  return view;
}

describe("StudyView", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(api.fetchSession).mockResolvedValue([item]);
    vi.mocked(api.submitAnswer).mockResolvedValue(ok);
  });

  it("hides the answer until asked, then marks the answer as studied", async () => {
    const view = await open();
    expect(view.text()).not.toContain("casa");
    await view.get('[data-test="show"]').trigger("click");
    expect(view.text()).toContain("casa");
    await view.get('[data-test="hide"]').trigger("click");
    expect(view.text()).not.toContain("casa");
    await view.get("input").trigger("keydown", { key: "c" });
    await view.get("input").setValue("casa");
    await view.get("form").trigger("submit");
    await flushPromises();
    const sent = vi.mocked(api.submitAnswer).mock.calls[0][0];
    expect(sent).toMatchObject({ typed: "casa", studied: true, skipped: false, backspaced: false });
    expect(sent.response_ms).toBeGreaterThanOrEqual(0);
    expect(view.text()).toContain("Correct");
  });

  it("reuses the answer id when a send is retried", async () => {
    vi.mocked(api.submitAnswer).mockRejectedValueOnce(new Error("offline"));
    const view = await open();
    await view.get('[data-test="know"]').trigger("click");
    await view.get("input").setValue("casa");
    await view.get("form").trigger("submit");
    await flushPromises();
    await view.get("form").trigger("submit");
    await flushPromises();
    const [first, second] = vi.mocked(api.submitAnswer).mock.calls;
    expect(second[0].answer_id).toBe(first[0].answer_id);
    expect(first[0].studied).toBe(false);
  });
});
