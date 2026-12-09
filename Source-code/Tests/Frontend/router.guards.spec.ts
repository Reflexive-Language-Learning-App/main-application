// Feature tests for `router/guards.ts`, added with explicit developer
// sign-off per Axiom 5. Falsifiable question: would this fail if the one
// `beforeEach` regressed on any of its three documented outcomes (deny,
// bounce, allow) — login-and-sessions.md §8's whole point is that no
// individual view decides its own authorization, so the guard is the only
// place this logic needs to be right.
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import type { RouteLocationNormalized } from "vue-router";

import { authGuard } from "../../Frontend/src/router/guards";
import { useAuthStore } from "../../Frontend/src/store/auth";

function routeWith(meta: Partial<{ public: boolean; authOnly: boolean }>, fullPath = "/app/settings") {
  return { meta, fullPath } as unknown as RouteLocationNormalized;
}

describe("authGuard", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("sends an unauthenticated visitor on a protected route to login, carrying the redirect", () => {
    const to = routeWith({}, "/app/settings");

    const result = authGuard(to, to, () => {});

    expect(result).toEqual({ name: "login", query: { redirect: "/app/settings" } });
  });

  it("lets an unauthenticated visitor reach a public route", () => {
    const to = routeWith({ public: true });

    expect(authGuard(to, to, () => {})).toBe(true);
  });

  it("bounces an already-authenticated visitor away from an authOnly route (e.g. /auth/login)", () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const to = routeWith({ public: true, authOnly: true });

    expect(authGuard(to, to, () => {})).toEqual({ name: "home" });
  });

  it("lets an authenticated visitor reach a protected, non-authOnly route", () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const to = routeWith({});

    expect(authGuard(to, to, () => {})).toBe(true);
  });

  it("lets an authenticated visitor reach a public route that isn't authOnly", () => {
    useAuthStore().$patch({ status: "authenticated", email: "person@example.com" });
    const to = routeWith({ public: true });

    expect(authGuard(to, to, () => {})).toBe(true);
  });
});
