// Feature tests for `router/navigate-after-login.ts`, added with explicit
// developer sign-off per Axiom 5. Falsifiable question: would this fail if
// the open-redirect guard regressed — i.e. if a `//host/path` value were
// ever handed to router.push instead of being rejected?
import { createRouter, createWebHistory } from "vue-router";
import { describe, expect, it } from "vitest";

import { navigateAfterLogin } from "../../Frontend/src/router/navigate-after-login";

function makeRouter() {
  return createRouter({
    history: createWebHistory(),
    routes: [
      { path: "/", name: "home", component: { template: "<div />" } },
      { path: "/app/settings", name: "settings", component: { template: "<div />" } },
    ],
  });
}

describe("navigateAfterLogin", () => {
  it("sends the visitor to a same-site redirect path", async () => {
    const router = makeRouter();
    await router.push("/");
    await router.isReady();

    await navigateAfterLogin(router, "/app/settings");

    expect(router.currentRoute.value.name).toBe("settings");
  });

  it("falls back to home when there is no redirect value", async () => {
    const router = makeRouter();
    await router.push("/app/settings");
    await router.isReady();

    await navigateAfterLogin(router, undefined);

    expect(router.currentRoute.value.name).toBe("home");
  });

  it("rejects a protocol-relative redirect (//host/path) as an open-redirect attempt", async () => {
    const router = makeRouter();
    await router.push("/app/settings");
    await router.isReady();

    await navigateAfterLogin(router, "//evil.example.com/x");

    // Must NOT have navigated to the attacker host; must land on home.
    expect(router.currentRoute.value.name).toBe("home");
  });

  it("rejects a redirect value that isn't a string", async () => {
    const router = makeRouter();
    await router.push("/app/settings");
    await router.isReady();

    await navigateAfterLogin(router, ["/app/settings"]);

    expect(router.currentRoute.value.name).toBe("home");
  });

  it("rejects a redirect that doesn't start with a slash (e.g. an absolute URL)", async () => {
    const router = makeRouter();
    await router.push("/app/settings");
    await router.isReady();

    await navigateAfterLogin(router, "https://evil.example.com");

    expect(router.currentRoute.value.name).toBe("home");
  });
});
