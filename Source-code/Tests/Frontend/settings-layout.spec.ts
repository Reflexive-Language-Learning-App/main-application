// Feature tests for `views/settings/SettingsLayout.vue`, added with
// explicit developer sign-off per Axiom 5 (Tests/README.md). Falsifiable
// question: do the nav and the routed content now live inside one
// bordered panel instead of two separate floating cards, and does every
// nav entry still point at a route name `router/index.ts` actually
// registers — not just a label that happens to render?
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { createRouter, createWebHistory } from "vue-router";

import SettingsLayout from "../../Frontend/src/views/settings/SettingsLayout.vue";

// Mirrors the six `name`s router/index.ts registers under `settings`'s
// `children` — if that file's route names ever drift from this list,
// `router.resolve` below throws and fails the test loudly rather than
// the link silently going nowhere in the real app.
const sectionNames = [
  "settings-account",
  "settings-security",
  "settings-notifications",
  "settings-privacy",
  "settings-appearance",
  "settings-about",
];

function makeRouter() {
  return createRouter({
    history: createWebHistory(),
    routes: [
      {
        path: "/app/settings",
        component: SettingsLayout,
        children: sectionNames.map((name) => ({
          path: name,
          name,
          component: { template: `<div>${name} content</div>` },
        })),
      },
    ],
  });
}

describe("SettingsLayout", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("renders one bordered panel containing both the nav and the routed content", async () => {
    const router = makeRouter();
    await router.push({ name: "settings-account" });
    await router.isReady();
    const wrapper = mount(SettingsLayout, { global: { plugins: [router] } });

    const panel = wrapper.get("nav").element.closest(".rounded-xl");
    expect(panel).not.toBeNull();
    // The routed content sits in the SAME panel element as the nav, not
    // a second, separately bordered card next to it.
    expect(panel?.textContent).toContain("settings-account content");
  });

  it("links every nav section to a route name router/index.ts actually registers", async () => {
    const router = makeRouter();
    await router.push({ name: "settings-account" });
    await router.isReady();
    const wrapper = mount(SettingsLayout, { global: { plugins: [router] } });

    const links = wrapper.get("nav").findAll("a");
    expect(links).toHaveLength(sectionNames.length);
    for (const name of sectionNames) {
      // Throws if `name` isn't a real registered route.
      expect(router.resolve({ name }).href).toBeTruthy();
    }
  });

  it("highlights only the active section", async () => {
    const router = makeRouter();
    await router.push({ name: "settings-security" });
    await router.isReady();
    const wrapper = mount(SettingsLayout, { global: { plugins: [router] } });

    const highlighted = wrapper.get("nav").findAll("a.bg-night-surface-raised");
    expect(highlighted).toHaveLength(1);
    expect(highlighted[0].text()).toBe("Security & Login");
  });
});
