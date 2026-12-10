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
 * The token itself is held in a module-level variable here (set by
 * `store/auth.ts` after login/register-then-login, cleared on logout)
 * and persisted to `sessionStorage` only so a page reload within the
 * same tab doesn't immediately require re-login — it is still the same
 * opaque, DB-backed, revocable token Stage 1 built (`auth.py`), not a
 * JWT, and `store/auth.ts`'s own note about `status` resetting on
 * reload still applies equally here (there is no `users/me` yet to
 * revalidate the restored token against — Stage 6, "queued").
 * `sessionStorage` (not `localStorage`) so the token does not outlive
 * the browser tab/window.
 */
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";

const TOKEN_STORAGE_KEY = "reflexive_access_token";

let authToken: string | null = null;
try {
  authToken = sessionStorage.getItem(TOKEN_STORAGE_KEY);
} catch {
  // Storage can throw in locked-down contexts (private browsing in some
  // engines, sandboxed iframes). Falling back to in-memory-only for the
  // session is strictly better than letting that throw break the app.
  authToken = null;
}

export function setAuthToken(token: string | null): void {
  authToken = token;
  try {
    if (token) {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Same reasoning as above — the in-memory copy is still set either way.
  }
}

export function getAuthToken(): string | null {
  return authToken;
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

export async function apiRequest(path: string, init: RequestInit = {}): Promise<Response> {
  const isFormBody = init.body instanceof URLSearchParams;
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    // No cookie to carry, so `credentials: "include"` has nothing to do
    // for this backend anymore — left out entirely rather than kept as
    // a no-op, so nothing here still implies a cookie-based session.
    headers: {
      ...(init.body && !isFormBody ? { "Content-Type": "application/json" } : {}),
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...init.headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await readErrorCode(response));
  }

  return response;
}
