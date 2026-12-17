// Feature tests for `layouts/AppLayout.vue`, added with explicit developer
// sign-off per Axiom 5 (Tests/README.md). Falsifiable question: does the
// night theme now cover the whole shell (root + header), not just the
// header the way it used to, and does "Log out" still clear the session
// and land on `/auth/login` after the restyle?
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createRouter, createWebHistory } from "vue-router";

import AppLayout from "../../Frontend/src/layouts/AppLayout.vue";
import { useAuthStore } from "../../Frontend/src/store/auth";

vi.mock("../../Frontend/src/lib/api/identity", () => ({
  logout: vi.fn(),
}));

import * as identityApi from "../../Frontend/src/lib/api/identity";

function makeRouter() {
  return createRouter({
    history: createWebHistory(),
    routes: [
      { path: "/app", name: "home", component: { template: "<div>home content</div>" } },
      { path: "/app/settings", name: "settings", component: { template: "<div>settings content</div>" } },
      { path: "/app/arena", name: "arena", component: { template: "<div>arena content</div>" } },
      { path: "/auth/login", name: "login", component: { template: "<div />" } },
    ],
  });
}

describe("AppLayout", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it("carries the night theme on the whole shell, not just the header", async () => {
    const router = makeRouter();
    await router.push("/app");
    await router.isReady();
    const wrapper = mount(AppLayout, { global: { plugins: [router] } });

    // `.app-shell` is what style.css hooks the whole-page remap onto —
    // if this slips off the root element, every `text-ink`/`bg-surface`
    // etc. inside the shell silently reverts to the light-mode colors.
    expect(wrapper.classes()).toContain("app-shell");
    expect(wrapper.classes()).toContain("bg-night-surface");
    expect(wrapper.get("header").classes()).toContain("bg-night-surface-raised");
  });

  it("renders the routed view inside <main>", async () => {
    const router = makeRouter();
    await router.push("/app");
    await router.isReady();
    const wrapper = mount(AppLayout, { global: { plugins: [router] } });

    expect(wrapper.get("main").text()).toContain("home content");
  });

  it("logging out clears the session and sends the user to /auth/login", async () => {
    vi.mocked(identityApi.logout).mockResolvedValueOnce(undefined);
    const auth = useAuthStore();
    auth.$patch({ status: "authenticated", email: "a@example.com" });
    const router = makeRouter();
    await router.push("/app");
    await router.isReady();
    const wrapper = mount(AppLayout, { global: { plugins: [router] } });

    await wrapper.get("button").trigger("click");
    await flushPromises();

    expect(identityApi.logout).toHaveBeenCalledOnce();
    expect(auth.isAuthenticated).toBe(false);
    expect(router.currentRoute.value.name).toBe("login");
  });
});
