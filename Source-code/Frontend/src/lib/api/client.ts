/**
 * Thin fetch wrapper shared by every `/api/identity/*` call.
 *
 * Identity & Auth §12 (updated 2026-12-10): the session is a `Bearer`
 * token in the `Authorization` header, not a cookie. This replaced the
 * original Stage 1 `reflexive_session` HttpOnly cookie specifically
 * because WebKit's Intelligent Tracking Prevention blocks all
 * third-party cookies unconditionally — no `SameSite`/`Secure` flag
 * combination gets a cross-site cookie into Safari's cookie jar, so no
 * amount of further backend tuning could have fixed it. A header the
 * frontend attaches explicitly has no such browser-level blocking,
 * because it isn't an ambient credential the browser is deciding whether
 * to carry.
 *
 * Both halves of the pair (`identity.ts`'s `login`/`refresh`) are held
 * in module-level variables here and persisted to `sessionStorage` only
 * so a page reload within the same tab doesn't immediately require
 * re-login — they are still the same opaque, DB-backed, revocable
 * tokens Stage 1 (access) and §12 (refresh, `tokens.py`) built, not
 * JWTs. `sessionStorage` (not `localStorage`) so neither token outlives
 * the browser tab/window — this is bearer-only; §13's cookie and "both"
 * sessions hold nothing here by design (see the hybrid note below and
 * `tryCookieRefresh`'s doc comment for how those two recover after a
 * reload without it).
 *
 * On a 401, `apiRequest` itself tries one `/api/identity/refresh`
 * (§12, `tokens.consume_and_rotate`) before giving up — this is the
 * client-side half of the rotation contract the backend enforces: the
 * refresh token is single-use, so a silent retry here (rather than
 * pushing that onto every caller) is what makes a short, 15-minute
 * access-token lifetime (`auth.py`) invisible to the rest of the app
 * under normal use. `skipAuthRetry` breaks the recursion for the
 * refresh call itself and for the one retry already taken.
 */
/**
 * **Hybrid (2026-12-11, §13):** cookie is the default transport again,
 * bearer is the fallback, and "both" is the Settings toggle.
 *
 * - `cookie`: nothing in JS at all — the tokens are `HttpOnly` cookies the
 *   browser attaches itself (hence `credentials: "include"` is back).
 * - `bearer`: exactly the §12 behaviour above, used only when the browser
 *   blocks cross-site cookies (`identity.ts` finds out by actually trying).
 * - `both`: the cookie *and* a derived bearer value, which is kept in
 *   memory only — deliberately not in `sessionStorage` — so the one thing
 *   injected JS can read is a short-lived value that is useless without
 *   the cookie it can't read.
 *
 * `transport` is what tells `tryRefresh` which refresh route to use; it is
 * `null` when there is no session (nothing to refresh).
 */
export type SessionTransport = "cookie" | "both" | "bearer";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";

const TOKEN_STORAGE_KEY = "reflexive_access_token";
const REFRESH_TOKEN_STORAGE_KEY = "reflexive_refresh_token";

function readStorage(key: string): string | null {
  try {
    return sessionStorage.getItem(key);
  } catch {
    // Storage can throw in locked-down contexts (private browsing in some
    // engines, sandboxed iframes). Falling back to in-memory-only for the
    // session is strictly better than letting that throw break the app.
    return null;
  }
}

function writeStorage(key: string, value: string | null): void {
  try {
    if (value) {
      sessionStorage.setItem(key, value);
    } else {
      sessionStorage.removeItem(key);
    }
  } catch {
    // Same reasoning as above — the in-memory copy is still set either way.
  }
}

let authToken: string | null = readStorage(TOKEN_STORAGE_KEY);
let refreshToken: string | null = readStorage(REFRESH_TOKEN_STORAGE_KEY);
// A bearer session restored from `sessionStorage` after a reload is the
// only kind that can survive one; cookie/both sessions have nothing here.
let transport: SessionTransport | null = authToken || refreshToken ? "bearer" : null;

export function getTransport(): SessionTransport | null {
  return transport;
}

export function setTransport(next: SessionTransport | null): void {
  transport = next;
}

/** `persist: false` keeps the token in memory only (the "both" bearer half). */
export function setAuthToken(token: string | null, persist = true): void {
  authToken = token;
  writeStorage(TOKEN_STORAGE_KEY, persist ? token : null);
}

// The "extra security" (use both) choice. Per-browser, like the cookie
// capability it depends on; it is a preference, not a credential.
const USE_BOTH_KEY = "reflexive_use_both";

export function getUseBothPreference(): boolean {
  try {
    return localStorage.getItem(USE_BOTH_KEY) === "1";
  } catch {
    return false;
  }
}

export function setUseBothPreference(enabled: boolean): void {
  try {
    if (enabled) localStorage.setItem(USE_BOTH_KEY, "1");
    else localStorage.removeItem(USE_BOTH_KEY);
  } catch {
    // Same reasoning as `writeStorage`: the in-memory session still works.
  }
}

export function getAuthToken(): string | null {
  return authToken;
}

export function setRefreshToken(token: string | null): void {
  refreshToken = token;
  writeStorage(REFRESH_TOKEN_STORAGE_KEY, token);
}

export function getRefreshToken(): string | null {
  return refreshToken;
}

/** Drops both halves of the pair — logout, or a refresh that itself
 * came back invalid (the refresh token was reused/expired/revoked;
 * see `tokens.py`'s `RefreshTokenInvalid`), leaves nothing to retry
 * with. */
export function clearTokens(): void {
  setAuthToken(null);
  setRefreshToken(null);
  transport = null;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string | null,
  ) {
    super(code ?? `request_failed_${status}`);
  }
}

/**
 * fastapi-users reports errors as `{"detail": "SOME_CODE"}` (most routes)
 * or `{"detail": {"code": "SOME_CODE", "reason": "..."}}` (a few, e.g.
 * weak-password). Either shape reduces to a string code callers can
 * switch on; anything else (a plain 404/502, a proxy error page) has no
 * code to extract.
 */
async function readErrorCode(response: Response): Promise<string | null> {
  try {
    const body: unknown = await response.clone().json();
    if (body && typeof body === "object" && "detail" in body) {
      const detail = (body as { detail: unknown }).detail;
      if (typeof detail === "string") return detail;
      if (detail && typeof detail === "object" && "code" in detail) {
        const code = (detail as { code: unknown }).code;
        if (typeof code === "string") return code;
      }
    }
  } catch {
    // Not JSON — nothing to extract.
  }
  return null;
}

interface ApiRequestOptions extends RequestInit {
  /** Set on the `/api/identity/refresh` call itself, and on the one
   * retry `apiRequest` takes after a successful refresh — without
   * this, a refresh token that's *also* stale (or a second 401 right
   * after rotating) would recurse into `tryRefresh` again instead of
   * surfacing the real 401 to the caller. */
  skipAuthRetry?: boolean;
}

async function doFetch(path: string, init: ApiRequestOptions): Promise<Response> {
  const isFormBody = init.body instanceof URLSearchParams;
  return fetch(`${API_BASE_URL}${path}`, {
    ...init,
    signal: init.signal ?? AbortSignal.timeout(20000),
    // Back (§13): cookie and "both" sessions ride on it. Harmless for a
    // bearer session — there is simply no cookie to send.
    credentials: "include",
    headers: {
      ...(init.body && !isFormBody ? { "Content-Type": "application/json" } : {}),
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...init.headers,
    },
  });
}

/** One refresh attempt, dispatched by transport. Reload gap (`Identity &
 * Auth — Initial Implementation on fastapi-users.md`, §13), fixed here:
 * `cookie` and `both` sessions keep no evidence in `sessionStorage`, so a
 * fresh page load always restarts `transport` as `null` — that is *not*
 * proof there's no session the way a missing `refreshToken` is for
 * bearer, only proof this tab hasn't learned the answer yet. So `null`
 * (like `"cookie"` and `"both"`) is routed to `tryCookieRefresh`, which
 * self-describes from the response instead of trusting a guess reload
 * just erased. Only `"bearer"` short-circuits on `refreshToken`, because
 * that evidence does survive a reload (`sessionStorage`). */
async function tryRefresh(): Promise<boolean> {
  if (transport === "bearer") {
    if (!refreshToken) return false;
    return tryBearerRefresh();
  }
  return tryCookieRefresh();
}

/** Refresh once. Keep credentials during network and service outages. */
async function tryBearerRefresh(): Promise<boolean> {
  try {
    const response = await doFetch("/api/identity/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
      skipAuthRetry: true,
    });
    if (!response.ok) {
      if (response.status >= 500 || response.status === 429) throw new ApiError(response.status, null);
      clearTokens();
      return false;
    }
    const pair = (await response.json()) as { access_token: string; refresh_token: string };
    setAuthToken(pair.access_token);
    setRefreshToken(pair.refresh_token);
    return true;
  } catch (error) {
    throw error instanceof ApiError ? error : new ApiError(0, "refresh_offline");
  }
}

/** Cookie / "both" refresh: the refresh token is an `HttpOnly` cookie, so
 * there is nothing client-side to send — and, unlike bearer, nothing
 * client-side needed to decide whether it's worth trying (see
 * `tryRefresh` above). Which kind of session this was is read back off
 * the response itself, the same way `session.py`'s `cookie_refresh`
 * route reads it off the refresh token's own prefix rather than
 * anything the caller claims: a `204` is a plain cookie session; a body
 * with `access_token` is a bound ("both") session handing back the
 * bearer half a reload wipes from memory. */
async function tryCookieRefresh(): Promise<boolean> {
  try {
    const response = await doFetch("/api/identity/cookie/refresh", {
      method: "POST",
      skipAuthRetry: true,
    });
    if (!response.ok) {
      if (response.status >= 500 || response.status === 429) throw new ApiError(response.status, null);
      clearTokens();
      return false;
    }
    if (response.status !== 204) {
      const body = (await response.json()) as { access_token?: string };
      if (body.access_token) {
        setAuthToken(body.access_token, false);
        setTransport("both");
        return true;
      }
    }
    setTransport("cookie");
    return true;
  } catch (error) {
    throw error instanceof ApiError ? error : new ApiError(0, "refresh_offline");
  }
}

let refreshing: Promise<boolean> | undefined;
let refreshVersion = 0;

export async function apiRequest(path: string, init: ApiRequestOptions = {}): Promise<Response> {
  const version = refreshVersion;
  const response = await doFetch(path, init);

  if (response.status === 401 && !init.skipAuthRetry) {
    const refreshed = version !== refreshVersion || await (refreshing ??= tryRefresh()
      .then(ok => { if (ok) refreshVersion++; return ok; })
      .finally(() => { refreshing = undefined; }));
    if (refreshed) {
      return apiRequest(path, { ...init, skipAuthRetry: true });
    }
  }

  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/api/identity/")) {
      window.dispatchEvent(new Event("session-expired"));
    }
    throw new ApiError(response.status, await readErrorCode(response));
  }

  return response;
}
