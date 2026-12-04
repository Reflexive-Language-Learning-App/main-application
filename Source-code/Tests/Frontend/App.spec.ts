// Smoke test for the Vue app shell mounting without error — the
// baseline-health check Axiom 6 asks for, not a feature test.
import { createPinia, setActivePinia } from "pinia";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import { createRouter, createWebHistory } from "vue-router";

import App from "../../Frontend/src/App.vue";

describe("App shell", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("mounts without throwing", async () => {
    const router = createRouter({
      history: createWebHistory(),
      routes: [{ path: "/", component: { template: "<div />" } }],
    });
    router.push("/");
    await router.isReady();

    const wrapper = mount(App, {
      global: { plugins: [router] },
    });

    expect(wrapper.exists()).toBe(true);
  });
});
