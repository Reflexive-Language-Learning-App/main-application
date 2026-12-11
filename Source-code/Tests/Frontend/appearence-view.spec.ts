// Regression test for `views/settings/AppearanceView.vue`. Falsifiable
// question: does the theme control offer Dark/Light/System, show the
// app's real current theme (Dark) as selected rather than a toggle stuck
// permanently "off", and show the same stub notice as every other
// unimplemented control when Light or System is picked?
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import AppearanceView from "../../Frontend/src/views/settings/AppearanceView.vue";

describe("AppearanceView theme control", () => {
  it("offers Dark, Light and System, with Dark selected by default", () => {
    const wrapper = mount(AppearanceView);
    const select = wrapper.get("#theme").element as HTMLSelectElement;

    const optionValues = [...select.options].map((o) => o.value);
    expect(optionValues).toEqual(["Dark", "Light", "System"]);
    expect(select.value).toBe("Dark");
  });

  it("shows no stub notice until the user tries to change it", () => {
    const wrapper = mount(AppearanceView);
    expect(wrapper.text()).not.toContain("Not built yet");
  });

  it("reverts to Dark and shows the stub notice when Light is picked", async () => {
    const wrapper = mount(AppearanceView);
    const select = wrapper.get("#theme");

    await select.setValue("Light");

    expect((select.element as HTMLSelectElement).value).toBe("Dark");
    expect(wrapper.text()).toContain("Not built yet");
  });

  it("reverts to Dark and shows the stub notice when System is picked", async () => {
    const wrapper = mount(AppearanceView);
    const select = wrapper.get("#theme");

    await select.setValue("System");

    expect((select.element as HTMLSelectElement).value).toBe("Dark");
    expect(wrapper.text()).toContain("Not built yet");
  });
});
