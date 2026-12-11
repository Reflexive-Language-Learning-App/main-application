// Regression test for `views/settings/AboutAcknowledgementsView.vue`.
// Falsifiable question: does the rendered package line actually contain a
// space between the package name and its version, or does Vue's template
// whitespace condensing silently eat it (as it did before this fix —
// `pkg_name1` immediately followed by `2.0.4` with nothing between them)?
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";

import AboutAcknowledgementsView from "../../Frontend/src/views/settings/AboutAcknowledgementsView.vue";

function mockManifest(packages: Array<Record<string, unknown>>) {
  global.fetch = vi.fn(async () => ({
    ok: true,
    json: async () => ({
      generatedAt: new Date().toISOString(),
      app: { name: "reflexive-frontend", version: "0.0.1" },
      packages,
    }),
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
  })) as any;
}

describe("AboutAcknowledgementsView", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders a space between a package's name and its version", async () => {
    mockManifest([
      {
        name: "pkg_name1",
        requested: "^2.0.4",
        group: "dependencies",
        version: "2.0.4",
        license: "MIT",
        homepage: null,
        resolved: true,
      },
    ]);

    const wrapper = mount(AboutAcknowledgementsView);
    await flushPromises();

    const items = wrapper.findAll("li");
    expect(items).toHaveLength(1);
    expect(items[0].text()).toBe("pkg_name1 2.0.4");
    // The specific regression: these must NOT be glued together.
    expect(items[0].text()).not.toContain("pkg_name12.0.4");
  });

  it("renders a space between name and version for a package with a homepage link too", async () => {
    mockManifest([
      {
        name: "pkg_name2",
        requested: "^1.0.0",
        group: "dependencies",
        version: "1.0.0",
        license: "MIT",
        homepage: "https://example.com/pkg2",
        resolved: true,
      },
    ]);

    const wrapper = mount(AboutAcknowledgementsView);
    await flushPromises();

    expect(wrapper.find("li").text()).toBe("pkg_name2 1.0.0");
  });

  it("renders a space between the app name and its version in the generated-at line", async () => {
    mockManifest([]);
    const wrapper = mount(AboutAcknowledgementsView);
    await flushPromises();

    const generatedLine = wrapper.findAll("p")[1].text();
    expect(generatedLine).toContain("reflexive-frontend v0.0.1");
    expect(generatedLine).not.toContain("reflexive-frontendv0.0.1");
  });
});
