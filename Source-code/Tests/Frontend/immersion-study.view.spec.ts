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

it("never silently turns Skip into a retry or calls deferred work complete", async () => {
  vi.mocked(api.fetchSession).mockResolvedValue([item]);
  vi.mocked(api.submitAnswer).mockRejectedValueOnce(new Error("offline"));
  const view = await open();
  await view.get('[data-test="know"]').trigger("click");
  await view.get("input").setValue("casa");
  await view.get("form").trigger("submit");
  await flushPromises();
  expect(view.find('[data-test="skip"]').exists()).toBe(false);
  await view.findAll("button").find(b => b.text() === "Set aside")!.trigger("click");
  expect(view.text()).toContain("Session incomplete");
  expect(view.text()).not.toContain("Session finished");
  view.unmount();
});

it("excludes interrupted timing and marks pasted answers as edited", async () => {
  vi.mocked(api.fetchSession).mockResolvedValue([{...item, kind:"review", answer:null}]);
  vi.mocked(api.submitAnswer).mockResolvedValue(ok);
  const view = await open();
  document.dispatchEvent(new Event("visibilitychange"));
  await view.get("input").trigger("paste");
  await view.get("input").setValue("casa");
  await view.get("form").trigger("submit");
  await flushPromises();
  expect(vi.mocked(api.submitAnswer).mock.calls.at(-1)![0]).toMatchObject({response_ms:null, backspaced:true});
  view.unmount();
});

it("accepts an answer after a ten-minute interruption without sending invalid timing", async () => {
  const {performanceClock} = await import("@/lib/arena");
  const clock = vi.spyOn(performanceClock,"now").mockReturnValue(10);
  try {
    vi.mocked(api.fetchSession).mockResolvedValue([{...item, kind:"review", answer:null}]);
    vi.mocked(api.submitAnswer).mockResolvedValue(ok);
    const view = await open();
    clock.mockReturnValue(610145);
    await view.get("input").setValue("casa");
    await view.get("form").trigger("submit");
    await flushPromises();
    expect(vi.mocked(api.submitAnswer).mock.calls.at(-1)![0].response_ms).toBeNull();
    expect(view.text()).toContain("Correct");
    view.unmount();
  } finally { clock.mockRestore(); }
});

it("allows editing a rejected answer instead of retrying a permanent failure", async () => {
  const {ApiError} = await import("@/lib/api/client");
  vi.mocked(api.fetchSession).mockResolvedValue([{...item, kind:"review", answer:null}]);
  vi.mocked(api.submitAnswer).mockRejectedValueOnce(new ApiError(422,null)).mockResolvedValue(ok);
  const view = await open();
  await view.get("input").setValue("cas");
  await view.get("form").trigger("submit");
  await flushPromises();
  await view.get("input").setValue("casa");
  await view.get("form").trigger("submit");
  await flushPromises();
  const [first,second] = vi.mocked(api.submitAnswer).mock.calls.slice(-2);
  expect(second[0].answer_id).not.toBe(first[0].answer_id);
  expect(second[0].typed).toBe("casa");
  view.unmount();
});
