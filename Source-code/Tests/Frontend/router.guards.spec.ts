// Feature tests for `router/guards.ts`, added with explicit developer
// sign-off per Axiom 5. Falsifiable question: would this fail if the one
// `beforeEach` regressed on any of its documented outcomes (deny, bounce,
// allow, and — added with the guard-await build — awaiting hydration
// before any of those three are decided) — login-and-sessions.md §8's
// whole point is that no individual view decides its own authorization,
// so the guard is the only place this logic needs to be right.
//
// `authGuard` is async now, so every call is awaited. `identity.ts`'s
// `getSession` is mocked rather than left to hit real `fetch`: the first
// four tests never patch `status`, so they exercise the *real*
// `ensureHydrated()` from a fresh, `"unknown"` store — an unmocked
// `getSession()` resolves `undefined` there, which `ensureHydrated`
// treats the same as "no session" (see `store.auth.spec.ts` for that
// behaviour tested directly).
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { RouteLocationNormalized } from "vue-router";

import { authGuard } from "../../Frontend/src/router/guards";
import { useAuthStore } from "../../Frontend/src/store/auth";

vi.mock("../../Frontend/src/lib/api/identity", () => ({
  getSession: vi.fn(),
}));

function routeWith(meta: Partial<{ public: boolean; authOnly: boolean }>, fullPath = "/app/settings") {
  return { meta, fullPath } as unknown as RouteLocationNormalized;
}

describe("authGuard", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("sends an unauthenticated visitor on a protected route to login, carrying the redirect", async () => {
    const to = routeWith({}, "/app/settings");

    const result = await authGuard(to, to, () => {});

    expect(result).toEqual({ name: "login", query: { redirect: "/app/settings" } });
  });

  it("lets an unauthenticated visitor reach a public route", async () => {
    const to = routeWith({ public: true });

    expect(await authGuard(to, to, () => {})).toBe(true);
  });

  it("bounces an already-authenticated visitor away from an authOnly route (e.g. /auth/login)", async () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const to = routeWith({ public: true, authOnly: true });

    expect(await authGuard(to, to, () => {})).toEqual({ name: "home" });
  });

  it("lets an authenticated visitor reach a protected, non-authOnly route", async () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const to = routeWith({});

    expect(await authGuard(to, to, () => {})).toBe(true);
  });

  it("lets an authenticated visitor reach a public route that isn't authOnly", async () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const to = routeWith({ public: true });

    expect(await authGuard(to, to, () => {})).toBe(true);
  });

  // --- Guard-await (added with this build) --------------------------------
  // Falsifiable question this build answers: does a reloaded page with a
  // genuinely live session (any transport) land on its intended route
  // without a `/login` flash, and does a genuinely logged-out reload
  // still get sent to `/login` — even though the check is now async?

  it("awaits hydration before deciding, so a reload with a genuinely live session doesn't flash /login", async () => {
    const auth = useAuthStore();
    expect(auth.status).toBe("unknown"); // fresh store = simulated reload
    vi.spyOn(auth, "ensureHydrated").mockImplementation(async () => {
      auth.$patch({ status: "authenticated", email: "person@example.com", transport: "cookie" });
    });
    const to = routeWith({}, "/app/settings");

    const result = await authGuard(to, to, () => {});

    expect(auth.ensureHydrated).toHaveBeenCalledOnce();
    expect(result).toBe(true); // not redirected to login
  });

  it("still sends a genuinely logged-out reload to /login, once hydration resolves unauthenticated", async () => {
    const auth = useAuthStore();
    expect(auth.status).toBe("unknown"); // fresh store = simulated reload
    vi.spyOn(auth, "ensureHydrated").mockImplementation(async () => {
      auth.$patch({ status: "unauthenticated" });
    });
    const to = routeWith({}, "/app/settings");

    const result = await authGuard(to, to, () => {});

    expect(result).toEqual({ name: "login", query: { redirect: "/app/settings" } });
  });
});
