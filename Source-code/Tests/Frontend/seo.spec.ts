import { beforeEach, describe, expect, it } from "vitest";

import { applySeo } from "../../Frontend/src/lib/seo";

const robots = () => document.head.querySelector('meta[name="robots"]')?.getAttribute("content");
const canonical = () => document.head.querySelector('link[rel="canonical"]')?.getAttribute("href");

describe("applySeo", () => {
  beforeEach(() => {
    document.head.innerHTML = '<meta property="og:url" content="https://example.test/">';
  });

  it("indexes a public page and sets its canonical address", () => {
    applySeo({ name: "register", path: "/auth/register" });
    expect(robots()).toBe("index, follow");
    expect(canonical()).toBe("https://example.test/auth/register");
  });

  it("removes the canonical address on a private page", () => {
    applySeo({ name: "intro", path: "/" });
    applySeo({ name: "home", path: "/app" });
    expect(robots()).toBe("noindex");
    expect(canonical()).toBeUndefined();
  });

  it("adds no canonical address when the site address is unknown", () => {
    document.head.innerHTML = "";
    applySeo({ name: "intro", path: "/" });
    expect(canonical()).toBeUndefined();
  });
});
