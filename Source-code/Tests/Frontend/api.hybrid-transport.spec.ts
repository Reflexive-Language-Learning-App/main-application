// Feature tests for the frontend half of §13 (hybrid transport, commit
// 87327ad): `lib/api/identity.ts` picks the transport, `lib/api/client.ts`
// carries it and routes refreshes. Added with explicit developer sign-off
// per Axiom 5.
//
// Falsifiable question: does the client pick cookie when the probe says
// cookies work and bearer when it says they don't — and in each mode put
// the credential only where §13 says (nothing in JS for cookie, memory-only
// proof for "both", sessionStorage for bearer) and refresh through the
// matching route?
//
// `fetch` is replaced with a tiny fake server per test. Both modules keep
// module-level state (tokens, transport, cached probe result), so every
// test gets fresh copies via `vi.resetModules()` + dynamic import.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

type Handler = (init: RequestInit) => Response | Promise<Response>;
type Call = { key: string; init: RequestInit };

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
const noContent = () => new Response(null, { status: 204 });

let calls: Call[];

/** Routes are `"METHOD /path"` keys. An unrouted call fails the test loudly. */
function serve(routes: Record<string, Handler | Handler[]>) {
  const queues = new Map(
    Object.entries(routes).map(([k, v]) => [k, Array.isArray(v) ? [...v] : v]),
  );
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const key = `${init.method ?? "GET"} ${new URL(url).pathname}`;
      calls.push({ key, init });
      const route = queues.get(key);
      if (!route) throw new Error(`unexpected request: ${key}`);
      // An array is a sequence of answers for repeated calls.
      const handler = Array.isArray(route) ? (route.length > 1 ? route.shift()! : route[0]) : route;
      return handler(init);
    }),
  );
}

const probe = (works: boolean) => ({
  "POST /api/identity/session/cookie-probe": () => noContent(),
  "GET /api/identity/session/cookie-probe": () => json({ cookies_work: works }),
});

function header(init: RequestInit, name: string): string | undefined {
  return (init.headers as Record<string, string> | undefined)?.[name];
}

async function load() {
  const client = await import("../../Frontend/src/lib/api/client");
  const identity = await import("../../Frontend/src/lib/api/identity");
  return { client, identity };
}

beforeEach(() => {
  vi.resetModules();
  sessionStorage.clear();
  localStorage.clear();
  calls = [];
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("login transport selection", () => {
  it("uses cookie login when the probe says cookies work, and holds nothing in JS", async () => {
    serve({ ...probe(true), "POST /api/identity/cookie/login": () => noContent() });
    const { client, identity } = await load();

    await identity.login("a@example.com", "pw");

    expect(calls.map((c) => c.key)).toEqual([
      "POST /api/identity/session/cookie-probe",
      "GET /api/identity/session/cookie-probe",
      "POST /api/identity/cookie/login",
    ]);
    expect(client.getTransport()).toBe("cookie");
    expect(client.getAuthToken()).toBeNull();
    expect(client.getRefreshToken()).toBeNull();
    expect(sessionStorage.length).toBe(0);
    // Every request asks the browser to attach cookies.
    expect(calls.every((c) => c.init.credentials === "include")).toBe(true);
  });

  it("falls back to bearer login when the probe says cookies don't work (Safari)", async () => {
    serve({
      ...probe(false),
      "POST /api/identity/login": () => json({ access_token: "acc", refresh_token: "ref", token_type: "bearer" }),
    });
    const { client, identity } = await load();

    await identity.login("a@example.com", "pw");

    expect(calls.map((c) => c.key)).not.toContain("POST /api/identity/cookie/login");
    expect(client.getTransport()).toBe("bearer");
    expect(client.getAuthToken()).toBe("acc");
    expect(sessionStorage.getItem("reflexive_access_token")).toBe("acc");
    expect(sessionStorage.getItem("reflexive_refresh_token")).toBe("ref");
  });

  it("switches to 'both' after cookie login when the preference is set, keeping the proof in memory only", async () => {
    localStorage.setItem("reflexive_use_both", "1");
    serve({
      ...probe(true),
      "POST /api/identity/cookie/login": () => noContent(),
      "POST /api/identity/session/transport": () => json({ transport: "both", access_token: "proof" }),
      "GET /api/identity/session": () => json({ email: "a@example.com", transport: "both" }),
    });
    const { client, identity } = await load();

    await identity.login("a@example.com", "pw");

    const switchCall = calls.find((c) => c.key === "POST /api/identity/session/transport")!;
    expect(JSON.parse(switchCall.init.body as string)).toEqual({ transport: "both" });
    expect(client.getTransport()).toBe("both");
    expect(client.getAuthToken()).toBe("proof");
    expect(sessionStorage.getItem("reflexive_access_token")).toBeNull();

    await client.apiRequest("/api/identity/session");
    expect(header(calls.at(-1)!.init, "Authorization")).toBe("Bearer proof");
  });

  it("ignores the 'both' preference on a browser without cookies", async () => {
    localStorage.setItem("reflexive_use_both", "1");
    serve({
      ...probe(false),
      "POST /api/identity/login": () => json({ access_token: "acc", refresh_token: "ref" }),
    });
    const { client, identity } = await load();

    await identity.login("a@example.com", "pw");

    expect(calls.map((c) => c.key)).not.toContain("POST /api/identity/session/transport");
    expect(client.getTransport()).toBe("bearer");
  });

  it("stays on the cookie session if the switch to 'both' fails during login", async () => {
    localStorage.setItem("reflexive_use_both", "1");
    serve({
      ...probe(true),
      "POST /api/identity/cookie/login": () => noContent(),
      "POST /api/identity/session/transport": () => json({ detail: "boom" }, 500),
    });
    const { client, identity } = await load();

    await expect(identity.login("a@example.com", "pw")).resolves.toBeUndefined();
    expect(client.getTransport()).toBe("cookie");
  });
});

describe("cookie probe", () => {
  it("caches a definite answer", async () => {
    serve(probe(true));
    const { identity } = await load();

    expect(await identity.cookiesAvailable()).toBe(true);
    expect(await identity.cookiesAvailable()).toBe(true);
    expect(calls).toHaveLength(2); // one POST + one GET, not two of each
  });

  it("does not cache a network failure as 'no cookies'", async () => {
    serve({
      "POST /api/identity/session/cookie-probe": [
        () => Promise.reject(new TypeError("network down")),
        () => noContent(),
      ],
      "GET /api/identity/session/cookie-probe": () => json({ cookies_work: true }),
    });
    const { identity } = await load();

    expect(await identity.cookiesAvailable()).toBe(false);
    expect(await identity.cookiesAvailable()).toBe(true);
  });
});

describe("switchTransport", () => {
  it("refuses up front, without calling the server, when cookies are unavailable", async () => {
    serve(probe(false));
    const { client, identity } = await load();

    await expect(identity.switchTransport("both")).rejects.toMatchObject({
      code: "COOKIES_UNAVAILABLE",
    });
    expect(calls.map((c) => c.key)).not.toContain("POST /api/identity/session/transport");
    expect(client.getTransport()).toBeNull();
  });

  it("drops the bearer pair when converting a bearer session to cookie", async () => {
    serve({
      ...probe(true),
      "POST /api/identity/session/transport": () => json({ transport: "cookie" }),
    });
    const { client, identity } = await load();
    client.setAuthToken("acc");
    client.setRefreshToken("ref");
    client.setTransport("bearer");

    await identity.switchTransport("cookie");

    expect(client.getTransport()).toBe("cookie");
    expect(client.getAuthToken()).toBeNull();
    expect(client.getRefreshToken()).toBeNull();
    expect(sessionStorage.length).toBe(0);
  });
});

describe("refresh on 401 routes by transport", () => {
  it("cookie: calls /cookie/refresh, then retries once", async () => {
    serve({
      "GET /api/thing": [() => json({}, 401), () => json({ ok: true })],
      "POST /api/identity/cookie/refresh": () => noContent(),
    });
    const { client } = await load();
    client.setTransport("cookie");

    const res = await client.apiRequest("/api/thing");

    expect(await res.json()).toEqual({ ok: true });
    expect(calls.map((c) => c.key)).toEqual([
      "GET /api/thing",
      "POST /api/identity/cookie/refresh",
      "GET /api/thing",
    ]);
    expect(calls[1].init.body).toBeUndefined(); // refresh token is the HttpOnly cookie
  });

  it("both: the refreshed proof replaces the old one in memory and is used on the retry", async () => {
    serve({
      "GET /api/thing": [() => json({}, 401), () => json({ ok: true })],
      "POST /api/identity/cookie/refresh": () => json({ access_token: "proof-2" }),
    });
    const { client } = await load();
    client.setTransport("both");
    client.setAuthToken("proof-1", false);

    await client.apiRequest("/api/thing");

    expect(header(calls[0].init, "Authorization")).toBe("Bearer proof-1");
    expect(header(calls[2].init, "Authorization")).toBe("Bearer proof-2");
    expect(sessionStorage.getItem("reflexive_access_token")).toBeNull();
  });

  it("bearer: sends the refresh token in the body to /refresh and stores the rotated pair", async () => {
    serve({
      "GET /api/thing": [() => json({}, 401), () => json({ ok: true })],
      "POST /api/identity/refresh": () => json({ access_token: "acc-2", refresh_token: "ref-2" }),
    });
    const { client } = await load();
    client.setAuthToken("acc-1");
    client.setRefreshToken("ref-1");
    client.setTransport("bearer");

    await client.apiRequest("/api/thing");

    expect(JSON.parse(calls[1].init.body as string)).toEqual({ refresh_token: "ref-1" });
    expect(header(calls[2].init, "Authorization")).toBe("Bearer acc-2");
    expect(sessionStorage.getItem("reflexive_refresh_token")).toBe("ref-2");
  });

  it("a rejected cookie refresh ends the session and surfaces the original 401", async () => {
    serve({
      "GET /api/thing": () => json({ detail: "Unauthorized" }, 401),
      "POST /api/identity/cookie/refresh": () => json({ detail: "REFRESH_TOKEN_INVALID" }, 401),
    });
    const { client } = await load();
    client.setTransport("cookie");

    await expect(client.apiRequest("/api/thing")).rejects.toMatchObject({ status: 401 });
    expect(client.getTransport()).toBeNull();
    expect(calls.filter((c) => c.key === "GET /api/thing")).toHaveLength(1);
  });

  // §13 "Reload gap", fixed: after a page reload a cookie session has
  // nothing in sessionStorage, so `transport` restarts as `null` — that
  // must not be treated as "no session" the way it legitimately is for
  // bearer. `tryRefresh` now routes a `null` transport to
  // `tryCookieRefresh` instead of giving up before ever asking the
  // server. This was `it.fails` while the gap existed; it now asserts
  // for real.
  it("after a reload, a cookie session still refreshes through /cookie/refresh", async () => {
    serve({
      "GET /api/thing": [() => json({}, 401), () => json({ ok: true })],
      "POST /api/identity/cookie/refresh": () => noContent(),
    });
    const { client } = await load(); // fresh module = reloaded page, empty sessionStorage

    const res = await client.apiRequest("/api/thing");

    expect(await res.json()).toEqual({ ok: true });
    expect(calls.map((c) => c.key)).toEqual([
      "GET /api/thing",
      "POST /api/identity/cookie/refresh",
      "GET /api/thing",
    ]);
    expect(client.getTransport()).toBe("cookie"); // learned from the response, not assumed beforehand
  });

  // Same gap, "both" half: the in-memory bearer proof is also gone after
  // a reload, not just the `transport` label. `tryCookieRefresh` must
  // recover it from the response body (`access_token`) rather than from
  // a `transport === "both"` check it has no way to pass post-reload.
  it("after a reload, a 'both' session recovers its bearer proof through /cookie/refresh", async () => {
    serve({
      "GET /api/thing": [() => json({}, 401), () => json({ ok: true })],
      "POST /api/identity/cookie/refresh": () => json({ access_token: "proof-recovered" }),
    });
    const { client } = await load(); // fresh module = reloaded page, no transport, no proof in memory

    await client.apiRequest("/api/thing");

    expect(client.getTransport()).toBe("both");
    expect(client.getAuthToken()).toBe("proof-recovered");
    expect(header(calls[2].init, "Authorization")).toBe("Bearer proof-recovered");
    expect(sessionStorage.getItem("reflexive_access_token")).toBeNull(); // still memory-only
  });
});

// Boot-time rehydration (added 2026-12-11): `getSession` is what
// `store/auth.ts`'s `ensureHydrated()` calls on a reloaded page, so this
// exercises the "any transport" half of that build's falsifiable question
// directly against `GET /api/identity/session` — including the case
// where the first call 401s and only succeeds after `apiRequest`'s own
// refresh-and-retry (the §13 reload-gap fix this build builds on).
describe("getSession (boot-time rehydration)", () => {
  it("returns the live session's email and transport on a plain 200", async () => {
    serve({
      "GET /api/identity/session": () => json({ email: "a@example.com", transport: "cookie" }),
    });
    const { identity } = await load();

    await expect(identity.getSession()).resolves.toEqual({
      email: "a@example.com",
      transport: "cookie",
    });
  });

  it("returns null, rather than throwing, when there is no session (401 with nothing left to refresh)", async () => {
    serve({
      "GET /api/identity/session": () => json({ detail: "Unauthorized" }, 401),
      "POST /api/identity/cookie/refresh": () => json({ detail: "REFRESH_TOKEN_INVALID" }, 401),
    });
    const { identity } = await load(); // fresh module = reloaded page, transport unknown

    await expect(identity.getSession()).resolves.toBeNull();
  });

  it("recovers a genuinely live cookie session after a reload (401 → /cookie/refresh → retry succeeds)", async () => {
    serve({
      "GET /api/identity/session": [
        () => json({ detail: "Unauthorized" }, 401),
        () => json({ email: "a@example.com", transport: "cookie" }),
      ],
      "POST /api/identity/cookie/refresh": () => noContent(),
    });
    const { identity, client } = await load(); // fresh module = reloaded page, transport unknown

    await expect(identity.getSession()).resolves.toEqual({
      email: "a@example.com",
      transport: "cookie",
    });
    expect(client.getTransport()).toBe("cookie"); // learned from the refresh response
  });

  it("recovers a genuinely live bearer session after a reload, using the sessionStorage refresh token", async () => {
    sessionStorage.setItem("reflexive_access_token", "acc-1");
    sessionStorage.setItem("reflexive_refresh_token", "ref-1");
    serve({
      "GET /api/identity/session": [
        () => json({ detail: "Unauthorized" }, 401),
        () => json({ email: "a@example.com", transport: "bearer" }),
      ],
      "POST /api/identity/refresh": () => json({ access_token: "acc-2", refresh_token: "ref-2" }),
    });
    const { identity } = await load(); // fresh module, but bearer evidence survives in sessionStorage

    await expect(identity.getSession()).resolves.toEqual({
      email: "a@example.com",
      transport: "bearer",
    });
  });
});

describe("logout", () => {
  it("clears every credential and the transport even when the server call fails", async () => {
    serve({ "POST /api/identity/logout": () => json({ detail: "boom" }, 500) });
    const { client, identity } = await load();
    client.setAuthToken("acc");
    client.setRefreshToken("ref");
    client.setTransport("bearer");

    await expect(identity.logout()).rejects.toBeTruthy();

    expect(client.getAuthToken()).toBeNull();
    expect(client.getRefreshToken()).toBeNull();
    expect(client.getTransport()).toBeNull();
    expect(sessionStorage.length).toBe(0);
  });
});

it("rotates the session once when overlapping requests expire together", async () => {
  const client = await import("@/lib/api/client");
  serve({
    "GET /api/one": [() => json({},401), () => json({})],
    "GET /api/two": [() => json({},401), () => json({})],
    "POST /api/identity/cookie/refresh": () => noContent(),
  });
  await Promise.all([client.apiRequest("/api/one"), client.apiRequest("/api/two")]);
  expect(calls.filter(c => c.key.endsWith("/refresh"))).toHaveLength(1);
  expect(calls[0].init.signal).toBeTruthy();
});
