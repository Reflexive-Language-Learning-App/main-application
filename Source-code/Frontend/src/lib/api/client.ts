/**
 * Thin fetch wrapper shared by every `/api/identity/*` call.
 *
 * `credentials: "include"` is load-bearing: Stage 1's auth backend
 * (`app/modules/identity/auth.py`) is a single HttpOnly session cookie
 * (`reflexive_session`), not a bearer token this client could attach
 * itself — the browser has to be told to send/accept it on every request.
 *
 * Known gap, not fixed here: the cookie is `Secure` + `SameSite=None`
 * (Implementation doc §3, for the eventual Vercel/Render split), which
 * needs HTTPS and a CORS policy on the backend that allows this origin
 * with credentials. Proving that round-trip is Stage 2 of the Identity &
 * Auth ladder — "current", not "done" — and is backend work, not this
 * file's job. Until Stage 2 ships, calls from here may fail on
 * CORS/cookie-secure grounds even when the request itself is correct.
 */
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";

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
    credentials: "include",
    headers: {
      ...(init.body && !isFormBody ? { "Content-Type": "application/json" } : {}),
      ...init.headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(response.status, await readErrorCode(response));
  }

  return response;
}
