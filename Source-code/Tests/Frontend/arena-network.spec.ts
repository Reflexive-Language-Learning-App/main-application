import { afterEach, expect, it, vi } from "vitest";
import { forget, payload, recover, remember, retry, type Pending } from "../../Frontend/src/lib/api/arena";
import { ApiError } from "../../Frontend/src/lib/api/client";
import { createSprint } from "../../Frontend/src/lib/arena/sprint";
import { spanishLayout } from "../../Frontend/src/lib/arena";

afterEach(() => {
  vi.useRealTimers();
  localStorage.clear();
});

it("backs off four times and preserves the request on transient errors", async () => {
  vi.useFakeTimers();
  const calls: number[] = [];
  const start = Date.now();
  const result = retry(async () => {
    calls.push(Date.now() - start);
    if (calls.length < 5) throw new ApiError(503, null);
    return 27;
  }, new AbortController().signal);
  await vi.runAllTimersAsync();
  expect(await result).toBe(27);
  expect(calls).toEqual([0,1000,3000,7000,15000]);
});

it.each([401,403,404,410,422])("does not retry terminal status %s", async status => {
  const request = vi.fn().mockRejectedValue(new ApiError(status, null));
  await expect(retry(request, new AbortController().signal)).rejects.toMatchObject({ status });
  expect(request).toHaveBeenCalledTimes(1);
});

it("scopes recovery by account, session and expiry", () => {
  const pending = { owner: "first", session: crypto.randomUUID(), expires: Date.now() + 5000,
    body: { words: [] }, local: { skippedReview: [] } } as unknown as Pending;
  remember(pending);
  expect(recover("second")).toBeNull();
  forget({ ...pending, session: crypto.randomUUID() });
  expect(recover("first")).toEqual(pending);
  remember({ ...pending, expires: Date.now() - 1 });
  expect(recover("first")).toBeNull();
});

it("waits for begin, consumes issued order without recycling, keeps time on refill", () => {
  let time = 0;
  const words = [{ id: "one", answer: "a", accepted_answers: ["a"], prompt: "a",
    pos: "noun", context_hint: null, effort_units: 1 }];
  const s = createSprint({ issued: true, words, durationS: 30, layout: spanishLayout, clock: { now: () => time } });
  time = 6000;
  s.tick();
  expect(s.phase).toBe("countdown");
  s.acknowledge(1000);
  time += 300;
  const key = (code: string) => s.handleKey({ code, shift: false, repeat: false });
  key("KeyA");
  key("KeyA");
  expect(s.remainingWords()).toBe(0);
  time += 1000;
  words.push({ ...words[0]!, id: "two" });
  s.tick();
  time += 200;
  key("KeyB");
  key("Tab");
  time = 35000;
  s.tick();
  expect(payload(s.run!).words).toEqual([
    { word_id: "one", typed_answer: "a", reaction_ms: 300, deleted_units: 0, is_skipped: false },
    { word_id: "two", typed_answer: "b", reaction_ms: 200, deleted_units: 0, is_skipped: true },
  ]);
});
