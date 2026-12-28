import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import { afterEach, expect, it, vi } from "vitest";
import { guardRefresh } from "@/standalone";
import { installStudyHistory } from "@/router/study-history";
import ImmersionView from "@/views/immersion/ImmersionView.vue";
import { catalogue, move } from "@/lib/api/lessons";
import { fetchSession } from "@/lib/api/immersion";

vi.mock("@/lib/api/lessons");
vi.mock("@/lib/api/immersion");
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.resetAllMocks();
});

async function study(path: string, ready: boolean) {
  vi.stubGlobal("scrollTo", vi.fn());
  vi.mocked(catalogue).mockResolvedValue({
    language: ready ? "es" : "fr", languages: ready ? ["es"] : ["fr"],
    ready, continuing: [], due: 0, next_due: null, paused: 0, introduced: 0,
    topics: ready ? [{ key: "common", title: "Most common words", total: 1,
      remaining: 1, path: [], terms: [], starter: false, due: 0 }] : [],
  });
  vi.mocked(move).mockResolvedValue({ phase: "study", token: "a", feedback: null,
    prompt: "house", answer: "casa", size: 1, remaining: 1 });
  vi.mocked(fetchSession).mockResolvedValue([]);
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { name: "home", path: "/app", component: { template: "<div>Home</div>" } },
    { name: "study", path: "/app/study", component: ImmersionView },
  ] });
  installStudyHistory(router);
  await router.push(path);
  const view = mount({template: "<router-view />"}, {global: {plugins: [router]}});
  await flushPromises();
  return { router, view };
}

it("restores the library before Home on direct launch and resumes on Forward", async () => {
  const {router, view} = await study("/app/study?topic=common", true);
  expect(view.text()).toContain("casa");
  await view.get("[data-first]").trigger("click");
  await flushPromises();
  expect(move).toHaveBeenCalledTimes(2);
  router.back();
  await flushPromises();
  expect(router.currentRoute.value.fullPath).toBe("/app/study");
  expect(view.get("h1").text()).toBe("Topic library");
  router.forward();
  await flushPromises();
  expect(view.text()).toContain("casa");
  router.back();
  await flushPromises();
  router.back();
  await flushPromises();
  expect(view.text()).toBe("Home");
  view.unmount();
});

it("separates new and due words on a non-Spanish seed without the ZIP", async () => {
  const {router, view} = await study("/app/study", false);
  await view.get(".practice .primary").trigger("click");
  await flushPromises();
  expect(fetchSession).toHaveBeenCalledWith("fr", "learn");
  await view.findAll("nav button")[1].trigger("click");
  await flushPromises();
  expect(fetchSession).toHaveBeenCalledWith("fr", "review");
  router.back();
  await flushPromises();
  expect(view.text()).toContain("Study new words");
  view.unmount();
});

it("blocks standalone reload shortcuts and preserves force reload and tab shortcuts", () => {
  let standalone = true;
  vi.stubGlobal("matchMedia", () => ({matches: standalone}));
  function blocked(key: string, options: KeyboardEventInit = {}) {
    const e = new KeyboardEvent("keydown", { key, cancelable: true, ...options });
    guardRefresh(e);
    return e.defaultPrevented;
  }
  expect(blocked("F5")).toBe(true);
  expect(blocked("r", {ctrlKey:true})).toBe(true);
  expect(blocked("R", {metaKey:true})).toBe(true);
  expect(blocked("r", {ctrlKey:true, shiftKey:true})).toBe(false);
  expect(blocked("r")).toBe(false);
  standalone = false;
  expect(blocked("F5")).toBe(false);
});

it("keeps the library search when leaving a lesson", async () => {
  const {router, view} = await study("/app/study", true);
  await view.get('input[type="search"]').setValue("casa");
  await view.get(".common").trigger("click");
  await flushPromises();
  expect(view.text()).toContain("Meet the word");
  router.back();
  await flushPromises();
  expect((view.get('input[type="search"]').element as HTMLInputElement).value).toBe("casa");
  view.unmount();
});

it("restores focus and ignores a delayed lesson response after Back", async () => {
  const {router,view} = await study("/app/study",true);
  document.body.appendChild(view.element);
  const button = view.get(".common").element as HTMLButtonElement;
  button.focus();
  let release!: () => void;
  vi.mocked(move).mockImplementationOnce(() => new Promise(resolve => {
    release = () => resolve({phase:"study", token:"late", feedback:null, prompt:"late result",size:1,remaining:1});
  }));
  await view.get(".common").trigger("click");
  await flushPromises();
  router.back();
  await flushPromises();
  release();
  await flushPromises();
  expect(view.text()).not.toContain("late result");
  expect(document.activeElement).toBe(button);
  view.unmount();
  view.element?.remove();
});

it("restores only the same learner's draft and erases on logout", async () => {
  const {setLearner,draft} = await import("@/lib/immersion/continuity");
  setLearner("one@example.org");
  draft("lesson.a","cas");
  setLearner(null,true);
  expect(draft("lesson.a")).toBe("");
  setLearner("one@example.org");
  expect(draft("lesson.a")).toBe("cas");
  setLearner(null);
  setLearner("one@example.org");
  expect(draft("lesson.a")).toBe("");
  setLearner(null);
});
