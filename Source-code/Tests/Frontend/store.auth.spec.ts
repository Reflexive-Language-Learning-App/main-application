// Feature tests for `store/auth.ts`, added with explicit developer sign-off
// per Axiom 5. Falsifiable question: would this fail if the store's two
// documented edge cases regressed — register() leaving the caller logged
// out (fastapi-users' register router doesn't also start a session), and
// logout() clearing local state even when the network call itself fails?
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import * as client from "../../Frontend/src/lib/api/client";
import * as identityApi from "../../Frontend/src/lib/api/identity";
import { useAuthStore } from "../../Frontend/src/store/auth";

vi.mock("../../Frontend/src/lib/api/identity", () => ({
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  // §13 (2026-12-11): the store now also calls these two.
  cookiesAvailable: vi.fn(),
  switchTransport: vi.fn(),
}));

describe("useAuthStore", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  it("starts in the unknown, unauthenticated state", () => {
    const store = useAuthStore();
    expect(store.status).toBe("unknown");
    expect(store.isAuthenticated).toBe(false);
    expect(store.email).toBeNull();
    expect(store.transport).toBeNull();
  });

  it("login() calls the API and marks the store authenticated with the email", async () => {
    vi.mocked(identityApi.login).mockResolvedValueOnce(undefined);
    const store = useAuthStore();

    await store.login("person@example.com", "hunter2");

    expect(identityApi.login).toHaveBeenCalledWith("person@example.com", "hunter2");
    expect(store.isAuthenticated).toBe(true);
    expect(store.email).toBe("person@example.com");
  });

  it("login() does not flip the store authenticated when the API call rejects", async () => {
    vi.mocked(identityApi.login).mockRejectedValueOnce(new Error("bad credentials"));
    const store = useAuthStore();

    await expect(store.login("person@example.com", "wrong")).rejects.toThrow();
    expect(store.isAuthenticated).toBe(false);
    expect(store.email).toBeNull();
  });

  it("register() does not authenticate the caller (register-only backend route)", async () => {
    vi.mocked(identityApi.register).mockResolvedValueOnce(undefined);
    const store = useAuthStore();

    await store.register("new@example.com", "hunter2");

    expect(identityApi.register).toHaveBeenCalledWith("new@example.com", "hunter2");
    expect(store.isAuthenticated).toBe(false);
    expect(store.email).toBeNull();
  });

  it("logout() clears local state after a successful API call", async () => {
    vi.mocked(identityApi.logout).mockResolvedValueOnce(undefined);
    const store = useAuthStore();
    store.$patch({ status: "authenticated", email: "person@example.com" });

    await store.logout();

    expect(store.status).toBe("unauthenticated");
    expect(store.email).toBeNull();
  });

  it("logout() still clears local state even when the API call fails (e.g. cookie already invalid server-side)", async () => {
    // The store re-throws (try/finally, not try/catch) so a view can still
    // react to the failed network call — but local state must already be
    // cleared by the time that rejection reaches the caller.
    vi.mocked(identityApi.logout).mockRejectedValueOnce(new Error("already logged out"));
    const store = useAuthStore();
    store.$patch({ status: "authenticated", email: "person@example.com" });

    await expect(store.logout()).rejects.toThrow("already logged out");

    expect(store.status).toBe("unauthenticated");
    expect(store.email).toBeNull();
  });

  // --- §13 hybrid transport (added 2026-12-11, with sign-off) -------------

  it("login() reads the transport actually in use back from the client", async () => {
    // identity.login() decides cookie vs bearer itself; the store must
    // report what it chose, not assume.
    vi.mocked(identityApi.login).mockImplementationOnce(async () => {
      client.setTransport("bearer");
    });
    const store = useAuthStore();

    await store.login("person@example.com", "hunter2");

    expect(store.transport).toBe("bearer");
    expect(store.usesBoth).toBe(false);
    client.setTransport(null);
  });

  it("logout() clears the transport too", async () => {
    vi.mocked(identityApi.logout).mockResolvedValueOnce(undefined);
    const store = useAuthStore();
    store.$patch({ status: "authenticated", email: "person@example.com", transport: "both" });

    await store.logout();

    expect(store.transport).toBeNull();
  });

  it("setUseBoth(true) switches, saves the preference and reports 'both'", async () => {
    localStorage.clear();
    vi.mocked(identityApi.switchTransport).mockImplementationOnce(async () => {
      client.setTransport("both");
    });
    const store = useAuthStore();

    await store.setUseBoth(true);

    expect(identityApi.switchTransport).toHaveBeenCalledWith("both");
    expect(localStorage.getItem("reflexive_use_both")).toBe("1");
    expect(store.usesBoth).toBe(true);
    client.setTransport(null);
  });

  it("setUseBoth() leaves state and preference untouched when the switch fails", async () => {
    localStorage.clear();
    vi.mocked(identityApi.switchTransport).mockRejectedValueOnce(new Error("COOKIES_UNAVAILABLE"));
    const store = useAuthStore();
    store.$patch({ transport: "bearer" });

    await expect(store.setUseBoth(true)).rejects.toThrow();

    expect(store.transport).toBe("bearer");
    expect(localStorage.getItem("reflexive_use_both")).toBeNull();
  });

  it("checkCookieSupport() delegates to the real probe", async () => {
    vi.mocked(identityApi.cookiesAvailable).mockResolvedValueOnce(false);
    const store = useAuthStore();

    expect(await store.checkCookieSupport()).toBe(false);
    expect(identityApi.cookiesAvailable).toHaveBeenCalledOnce();
  });
});
