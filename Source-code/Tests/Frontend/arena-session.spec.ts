import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent } from "vue";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useSprintSession } from "../../Frontend/src/composables/arena/useSprintSession";
import { ApiError, apiRequest } from "../../Frontend/src/lib/api/client";
import { recover } from "../../Frontend/src/lib/api/arena";

vi.mock("../../Frontend/src/lib/api/client", async importOriginal => ({
  ...await importOriginal<typeof import("../../Frontend/src/lib/api/client")>(),
  apiRequest: vi.fn(),
}));

const request = vi.mocked(apiRequest);
const id = "12345678-1234-1234-1234-123456789012";
const run = { durationMs: 30000, words: [] };
const result = { words_solved: 0, net_score: 0, skips: 0, accuracy: 1,
  mismatches: 0, solved_units: 0, deleted_units: 0, units_per_sec: 0 };
function response(body: unknown) {
  return { json: async () => body } as Response;
}
function batch(index: number) {
  return response({ session_id: id, batch_index: index, words: [{
    word_id: String(index), answer: "a", accepted_answers: ["a"], effort_units: 1,
    prompt: "a", pos: "noun", context_hint: null,
  }] });
}

let dispose: (() => void) | undefined;
async function open() {
  let state!: ReturnType<typeof useSprintSession>;
  const wrapper = mount(defineComponent({
    setup() {
      state = useSprintSession(true);
      return () => null;
    },
  }));
  dispose = () => wrapper.unmount();
  await flushPromises();
  return state;
}

beforeEach(() => {
  request.mockReset().mockImplementation(async path => {
    if (path.endsWith("/users/me")) return response({ id: "owner" });
    if (path.endsWith("/start")) return batch(0);
    if (path.endsWith("/submit")) return response(result);
    throw new Error("Unexpected call " + path);
  });
});
afterEach(() => {
  dispose?.();
  vi.useRealTimers();
  localStorage.clear();
});

it("uses the original clock after a lost begin acknowledgement", async () => {
  const s = await open();
  await s.startSprint();
  vi.useFakeTimers();
  request.mockRejectedValueOnce(new TypeError("offline")).mockResolvedValueOnce(response({
    begin_at: "2026-01-01T00:00:00Z", server_now: "2026-01-01T00:00:01Z",
  }));
  const elapsed = s.begin();
  await vi.advanceTimersByTimeAsync(1000);
  expect(await elapsed).toBe(1000);
  expect(request.mock.calls.slice(-2).map(([path]) => path)).toEqual(
    Array(2).fill("/api/reflex-arena/sprints/" + id + "/begin"));
});

it("retries the same batch index and blocks overlapping refills", async () => {
  const s = await open();
  await s.startSprint();
  vi.useFakeTimers();
  request.mockRejectedValueOnce(new ApiError(503, null)).mockResolvedValueOnce(batch(1));
  const work = Promise.all([s.refill(), s.refill()]);
  await vi.advanceTimersByTimeAsync(1000);
  await work;
  const calls = request.mock.calls.filter(([url]) => url.endsWith("/next-batch"));
  expect(calls.map(([, init]) => init?.body)).toEqual(Array(2).fill('{"batch_index":1}'));
  expect(s.words.value.map(w => w.id)).toEqual(["0", "1"]);
});

it("restores a pending run after sign-in and clears only the saved session", async () => {
  const s = await open();
  await s.startSprint();
  request.mockRejectedValueOnce(new ApiError(401, null));
  await s.onFinished(run);
  expect(s.login.value).toBe(true);
  expect(recover("owner")?.session).toBe(id);
  dispose?.();
  const restored = await open();
  expect(restored.phase.value).toBe("results");
  expect(recover("owner")).toBeNull();
  expect(request.mock.calls.filter(([url]) => url.endsWith("/submit"))).toHaveLength(1);
});

it("does not send an old account's log after the account changes", async () => {
  const s = await open();
  await s.startSprint();
  request.mockResolvedValueOnce(response({ id: "another" }));
  await s.onFinished(run);
  expect(s.phase.value).toBe("error");
  expect(request.mock.calls.some(([url]) => url.endsWith("/submit"))).toBe(false);
  expect(recover("owner")?.session).toBe(id);
  expect(recover("another")).toBeNull();
});

it("cancels retry timers on unmount", async () => {
  const s = await open();
  await s.startSprint();
  vi.useFakeTimers();
  request.mockRejectedValueOnce(new TypeError("offline"));
  const pending = s.begin();
  await vi.advanceTimersByTimeAsync(0);
  expect(vi.getTimerCount()).toBe(1);
  dispose?.();
  dispose = undefined;
  expect(vi.getTimerCount()).toBe(0);
  expect(await pending).toBe(-1);
});

it("ignores a late refill after quitting", async () => {
  const s = await open();
  await s.startSprint();
  let release!: (value: Response) => void;
  request.mockImplementationOnce(() => new Promise<Response>(resolve => { release = resolve; }));
  const pending = s.refill();
  s.lobby();
  release(batch(1));
  await pending;
  expect(s.words.value).toHaveLength(1);
  expect(s.phase.value).toBe("lobby");
});

it("keeps Ranked at 60 seconds and presents verification rejection without fallback", async () => {
  const s = await open();
  s.ranked.value = true;
  request.mockResolvedValueOnce(response({ id: "owner" }))
    .mockRejectedValueOnce(new ApiError(403, "EMAIL_NOT_VERIFIED"));
  await s.startSprint();
  expect(s.durationS.value).toBe(60);
  expect(s.phase.value).toBe("error");
  expect(s.message.value).toContain("Verify");
  expect(s.words.value).toHaveLength(0);
});
