// Regression test for `components/settings/SettingsCard.vue`. Falsifiable
// question: does every settings bucket's content still add its own
// bordered/rounded/bg-surface box, nested inside SettingsLayout's single
// outer panel — the "two-island look... one level in" bug its own header
// comment now documents?
//
// `settings-layout.spec.ts`'s existing "one bordered panel" test mounts
// SettingsLayout with a plain stub `<div>` as the routed content, so it
// can't see this bug: the regression was a SECOND box added by the real
// per-page content (SettingsCard, or the About sub-views' own markup),
// not by SettingsLayout itself. Testing SettingsCard directly, and the
// About views that hand-roll the same markup, closes that gap.
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import SettingsCard from "../../Frontend/src/components/settings/SettingsCard.vue";
import AboutPrivacyPolicyView from "../../Frontend/src/views/settings/AboutPrivacyPolicyView.vue";
import AboutTermsView from "../../Frontend/src/views/settings/AboutTermsView.vue";
import AboutView from "../../Frontend/src/views/settings/AboutView.vue";

// None of these class names on a settings page's own root element —
// SettingsLayout's panel is the only border/rounded/bg-surface box a
// settings page should ever sit inside.
const boxClasses = ["rounded-xl", "border", "bg-surface"];

function assertNoOwnBox(rootElement: Element) {
  for (const cls of boxClasses) {
    expect(rootElement.classList.contains(cls)).toBe(false);
  }
}

describe("SettingsCard", () => {
  it("renders its content without its own border/bg box", () => {
    const wrapper = mount(SettingsCard, {
      props: { title: "Example", description: "An example section." },
      slots: { default: "<p>content</p>" },
    });
    assertNoOwnBox(wrapper.element);
  });
});

describe("About sub-views that don't use SettingsCard", () => {
  it("AboutPrivacyPolicyView renders without its own border/bg box", () => {
    const wrapper = mount(AboutPrivacyPolicyView);
    assertNoOwnBox(wrapper.element);
  });

  it("AboutTermsView renders without its own border/bg box", () => {
    const wrapper = mount(AboutTermsView);
    assertNoOwnBox(wrapper.element);
  });

  it("AboutView (the settings-about index) renders without its own border/bg box", () => {
    const wrapper = mount(AboutView);
    assertNoOwnBox(wrapper.element);
  });
});
