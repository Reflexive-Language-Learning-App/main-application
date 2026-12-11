// Feature tests for the §13 "Extra security" toggle, now living in
// `views/settings/SecurityLoginView.vue` (Settings redesign: the old flat
// `views/settings/SettingsView.vue` is retired — this is the same toggle
// moved, not re-tested from scratch; see that view's own header comment).
// Added with explicit developer sign-off per Axiom 5.
//
// Falsifiable question: does the toggle stay unusable (and say why) on a
// browser whose cookie probe fails — Safari by default — and does a failed
// switch leave the checkbox showing the mode actually in effect rather
// than the one the user clicked?
//
// The identity API is mocked; the store and the view are real. The view
// also calls `useRouter()` (for "sign out everywhere"), so a minimal real
// router is provided rather than mocked — same pattern as
// `router.navigate-after-login.spec.ts` / `App.spec.ts`.
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createRouter, createWebHistory } from "vue-router";

import { ApiError } from "../../Frontend/src/lib/api/client";
import * as identityApi from "../../Frontend/src/lib/api/identity";
import { useAuthStore } from "../../Frontend/src/store/auth";
import SecurityLoginView from "../../Frontend/src/views/settings/SecurityLoginView.vue";

vi.mock("../../Frontend/src/lib/api/identity", () => ({
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  cookiesAvailable: vi.fn(),
  switchTransport: vi.fn(),
  changePassword: vi.fn(),
  logoutAll: vi.fn(),
}));

function makeRouter() {
  return createRouter({
    history: createWebHistory(),
    routes: [
      { path: "/", name: "home", component: { template: "<div />" } },
      { path: "/auth/login", name: "login", component: { template: "<div />" } },
      { path: "/app/settings/security", name: "settings-security", component: { template: "<div />" } },
    ],
  });
}

async function render(opts: { cookies: boolean; transport: "cookie" | "both" | "bearer" }) {
  vi.mocked(identityApi.cookiesAvailable).mockResolvedValue(opts.cookies);
  const store = useAuthStore();
  store.$patch({ status: "authenticated", email: "a@example.com", transport: opts.transport });
  const router = makeRouter();
  await router.push("/app/settings/security");
  await router.isReady();
  const wrapper = mount(SecurityLoginView, { global: { plugins: [router] } });
  await flushPromises(); // let onMounted's probe resolve
  return { wrapper, store, box: wrapper.get<HTMLInputElement>("#use-both") };
}

describe("SecurityLoginView extra-security toggle", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    localStorage.clear();
  });

  it("is disabled with an explanation when the browser blocks cross-site cookies", async () => {
    const { wrapper, box } = await render({ cookies: false, transport: "bearer" });

    expect(box.element.disabled).toBe(true);
    expect(wrapper.get('[role="status"]').text()).toContain("blocks cross-site cookies");
    expect(wrapper.get('[data-testid="session-mode"]').text()).toBe("Bearer token (fallback)");
  });

  it("is enabled and unchecked on a plain cookie session", async () => {
    const { wrapper, box } = await render({ cookies: true, transport: "cookie" });

    expect(box.element.disabled).toBe(false);
    expect(box.element.checked).toBe(false);
    expect(wrapper.find('[role="status"]').exists()).toBe(false);
    expect(wrapper.get('[data-testid="session-mode"]').text()).toBe("Secure cookie");
  });

  it("shows 'checking' until the probe answers, with the toggle disabled meanwhile", async () => {
    let answer!: (v: boolean) => void;
    vi.mocked(identityApi.cookiesAvailable).mockReturnValue(new Promise((r) => (answer = r)));
    useAuthStore().$patch({ transport: "cookie" });
    const router = makeRouter();
    await router.push("/app/settings/security");
    await router.isReady();
    const wrapper = mount(SecurityLoginView, { global: { plugins: [router] } });

    expect(wrapper.text()).toContain("Checking what your browser supports");
    expect(wrapper.get<HTMLInputElement>("#use-both").element.disabled).toBe(true);

    answer(true);
    await flushPromises();
    expect(wrapper.get<HTMLInputElement>("#use-both").element.disabled).toBe(false);
  });

  it("turning it on switches to 'both' and remembers the choice", async () => {
    vi.mocked(identityApi.switchTransport).mockResolvedValue(undefined);
    const { wrapper, box } = await render({ cookies: true, transport: "cookie" });

    await box.setValue(true);
    await flushPromises();

    expect(identityApi.switchTransport).toHaveBeenCalledWith("both");
    expect(localStorage.getItem("reflexive_use_both")).toBe("1");
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
  });

  it("turning it off switches back to cookie and forgets the choice", async () => {
    localStorage.setItem("reflexive_use_both", "1");
    vi.mocked(identityApi.switchTransport).mockResolvedValue(undefined);
    const { box } = await render({ cookies: true, transport: "both" });
    expect(box.element.checked).toBe(true);

    await box.setValue(false);
    await flushPromises();

    expect(identityApi.switchTransport).toHaveBeenCalledWith("cookie");
    expect(localStorage.getItem("reflexive_use_both")).toBeNull();
  });

  it("a failed switch reverts the checkbox, keeps the old preference, and shows an error", async () => {
    vi.mocked(identityApi.switchTransport).mockRejectedValue(new ApiError(500, null));
    const { wrapper, box } = await render({ cookies: true, transport: "cookie" });

    await box.setValue(true);
    await flushPromises();

    expect(box.element.checked).toBe(false);
    expect(localStorage.getItem("reflexive_use_both")).toBeNull();
    expect(wrapper.get('[role="alert"]').text()).toContain("Couldn't change this setting");
  });

  it("COOKIES_UNAVAILABLE gets its own message", async () => {
    vi.mocked(identityApi.switchTransport).mockRejectedValue(new ApiError(0, "COOKIES_UNAVAILABLE"));
    const { wrapper, box } = await render({ cookies: true, transport: "cookie" });

    await box.setValue(true);
    await flushPromises();

    expect(wrapper.get('[role="alert"]').text()).toContain("blocks cross-site cookies");
  });
});
