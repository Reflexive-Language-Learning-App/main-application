// Feature tests for `views/home/HomeView.vue`, added with explicit
// developer sign-off per Axiom 5 (Tests/README.md). Falsifiable question:
// does the welcome panel still show the signed-in user's real email (or a
// plain fallback when there isn't one yet), and does "Manage account"
// resolve to the actual `settings` route rather than a hardcoded path
// that could silently drift from `router/index.ts`?
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { createRouter, createWebHistory } from "vue-router";

import HomeView from "../../Frontend/src/views/home/HomeView.vue";
import { useAuthStore } from "../../Frontend/src/store/auth";

function makeRouter() {
  return createRouter({
    history: createWebHistory(),
    routes: [
      { path: "/app", name: "home", component: { template: "<div />" } },
      { path: "/app/settings", name: "settings", component: { template: "<div />" } },
    ],
  });
}

describe("HomeView", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("greets the signed-in user by email", async () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const router = makeRouter();
    await router.push("/app");
    await router.isReady();
    const wrapper = mount(HomeView, { global: { plugins: [router] } });

    expect(wrapper.get("h1").text()).toBe("Welcome, person@example.com");
  });

  it("falls back to a plain greeting when there is no email yet", async () => {
    const router = makeRouter();
    await router.push("/app");
    await router.isReady();
    const wrapper = mount(HomeView, { global: { plugins: [router] } });

    expect(wrapper.get("h1").text()).toBe("Welcome");
  });

  it("'Manage account' resolves to the real settings route, not a hardcoded path", async () => {
    const router = makeRouter();
    await router.push("/app");
    await router.isReady();
    const wrapper = mount(HomeView, { global: { plugins: [router] } });

    const link = wrapper.get("a");
    expect(link.attributes("href")).toBe(router.resolve({ name: "settings" }).href);
  });
});
