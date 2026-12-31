import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import { afterEach, expect, it, vi } from "vitest";
import { catalogue, move } from "@/lib/api/lessons";
import { fetchSession } from "@/lib/api/immersion";
import { sentenceRequest } from "@/lib/api/sentences";
import { libraryView } from "@/lib/immersion/preferences";
import ImmersionView from "@/views/immersion/ImmersionView.vue";
import { installStudyHistory } from "@/router/study-history";

vi.mock("@/lib/api/lessons");
vi.mock("@/lib/api/immersion");
vi.mock("@/lib/api/sentences");
enableAutoUnmount(afterEach);
afterEach(() => {
  vi.resetAllMocks();
  vi.unstubAllGlobals();
  libraryView.value = "Grid";
});

async function setup(path = "/app/study", count = 0, total = 3, remaining = 2) {
  vi.stubGlobal("scrollTo", vi.fn());
  const topic = { key: "garden", title: "Garden", total, remaining, path: ["Outdoors", "Nature"],
    terms: [], starter: true, due: total ? 1 : 0, sentence_count: count };
  vi.mocked(catalogue).mockResolvedValue({
    language: "es", languages: ["es"], ready: true, continuing: [], paused: 0,
    introduced: 1, next_due: null, due: 7, topics: [topic],
  });
  vi.mocked(move).mockResolvedValue({ phase: "study", token: "test", feedback: null,
    prompt: "tree", answer: "árbol", size: 2, remaining: 2 });
  vi.mocked(fetchSession).mockResolvedValue([]);
  vi.mocked(sentenceRequest).mockResolvedValue({
    available: count, eligible: count, due: 1, attempt: null,
    preferences: { quiet: false, unrestricted: false },
  });
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { name: "home", path: "/app", component: { template: "<div>Home</div>" } },
    { name: "study", path: "/app/study", component: ImmersionView },
  ] });
  installStudyHistory(router);
  await router.push(path);
  const view = mount({ template: "<router-view />" }, { global: { plugins: [router] } });
  await flushPromises();
  return { router, view };
}

it.each(["Grid", "List", "Table"] as const)("requires a mode before starting vocabulary in %s", async mode => {
  libraryView.value = mode;
  const { router, view } = await setup();
  await view.get(mode === "Table" ? "tbody button" : ".topic").trigger("click");
  await flushPromises();
  expect(view.get("h1").text()).toBe("Garden");
  expect(move).not.toHaveBeenCalled();
  expect(sentenceRequest).not.toHaveBeenCalled();
  expect(view.get(".modes article:last-child button").attributes("disabled")).toBeDefined();
  await view.get(".modes article:first-child button").trigger("click");
  await flushPromises();
  expect(move).toHaveBeenCalledTimes(1);
  expect(view.text()).toContain("Meet the word");
  router.back();
  await flushPromises();
  expect(view.get(".modes").text()).toContain("Sentence learning");
  router.back();
  await flushPromises();
  expect(view.get("h1").text()).toBe("Topic library");
});

it("opens a new catalogue topic's sentence bank even after vocabulary completion", async () => {
  const { view } = await setup("/app/study?topic=garden", 8, 3, 0);
  expect(view.get(".modes article:first-child button").attributes("disabled")).toBeDefined();
  await view.get(".modes article:last-child button").trigger("click");
  await flushPromises();
  expect(sentenceRequest).toHaveBeenCalledWith(expect.objectContaining({ topic: "garden", action: "open", language: "es" }));
  expect(view.text()).toContain("Jumbler");
  expect(view.text()).toContain("Cloze");
  expect(move).not.toHaveBeenCalled();
});

it("filters due review by the selected topic", async () => {
  const { view } = await setup("/app/study?topic=garden");
  await view.get(".modes article .secondary").trigger("click");
  await flushPromises();
  expect(fetchSession).toHaveBeenCalledWith("es", "review", "garden");
});

it("explains both unavailable modes for empty topics", async () => {
  const { view } = await setup("/app/study?topic=garden", 0, 0, 0);
  expect(view.findAll(".modes article button:disabled")).toHaveLength(2);
  expect(move).not.toHaveBeenCalled();
});
