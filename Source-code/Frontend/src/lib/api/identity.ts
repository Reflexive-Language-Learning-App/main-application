/**
 * Typed client for `/api/identity/*`.
 *
 * `register`, `login`, and `logout` hit real, mounted routes — Stage 1 of
 * `Documentation/Implementation/Identity & Auth — Initial Implementation
 * on fastapi-users.md` is the only stage marked "done" as of this build.
 *
 * `requestPasswordReset`, `confirmPasswordReset`, and `confirmVerifyEmail`
 * call the paths §5's wire-contract table commits the backend to, but
 * those routers aren't mounted yet (Stages 4–5, "queued") — calling them
 * today 404s. They're written now, against that committed contract, so
 * the views below don't need to change once those stages ship. Per §7
 * ("Known Deviations"), both reset and verify will use a stateless,
 * single-use *link token* (fastapi-users' default), not the original
 * `password-reset.md`/`email-verification.md` proposal's separate
 * digit-code UI — these functions and the views that call them follow
 * that settled deviation, not the superseded proposal.
 */
import {
  ApiError,
  apiRequest,
  clearTokens,
  getUseBothPreference,
  setAuthToken,
  setRefreshToken,
  setTransport,
} from "./client";

export interface AuthUser {
  id: string;
  email: string;
  is_verified: boolean;
}

export async function register(email: string, password: string): Promise<AuthUser> {
  const response = await apiRequest("/api/identity/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  return (await response.json()) as AuthUser;
}

// --- Hybrid session transport (§13) ---------------------------------------
//
// Cookie is the default; bearer is the fallback for browsers that block
// cross-site cookies (WebKit/Safari). Whether *this* browser is one of
// those is found out by trying — never by sniffing the user agent, which
// would be wrong the day a browser's policy changes.

// Only a definite answer is cached. A network error says nothing about
// cookies, so it must not pin the app to bearer for the page's lifetime.
let cookieSupport: boolean | null = null;

/** Can a cross-site cookie survive a round trip in this browser? Sets a
 * throwaway cookie, then asks the server whether it came back. No session
 * is created, so a "no" leaves nothing behind. */
export async function cookiesAvailable(): Promise<boolean> {
  if (cookieSupport !== null) return cookieSupport;
  try {
    await apiRequest("/api/identity/session/cookie-probe", { method: "POST", skipAuthRetry: true });
    const response = await apiRequest("/api/identity/session/cookie-probe", { skipAuthRetry: true });
    const body = (await response.json()) as { cookies_work: boolean };
    cookieSupport = body.cookies_work === true;
    return cookieSupport;
  } catch {
    return false;
  }
}

// fastapi-users' get_auth_router expects OAuth2PasswordRequestForm —
// form-urlencoded `username`/`password`, not a JSON body. `username` is
// the form field name the library uses even though the value is an email.
//
// §12 (2026-12-10) bearer response: `{"access_token", "refresh_token",
// "token_type"}`. Both halves have to be captured here and handed to
// `client.ts` — without that, every request after login carries no
// `Authorization` header at all.
async function bearerLogin(email: string, password: string): Promise<void> {
  const body = new URLSearchParams({ username: email, password });
  const response = await apiRequest("/api/identity/login", { method: "POST", body });
  const pair = (await response.json()) as { access_token: string; refresh_token: string };
  setAuthToken(pair.access_token);
  setRefreshToken(pair.refresh_token);
  setTransport("bearer");
}

// §13: `204`, both tokens arrive as `HttpOnly` cookies — nothing to read.
async function cookieLogin(email: string, password: string): Promise<void> {
  const body = new URLSearchParams({ username: email, password });
  await apiRequest("/api/identity/cookie/login", { method: "POST", body });
  setTransport("cookie");
}

export async function login(email: string, password: string): Promise<void> {
  if (!(await cookiesAvailable())) {
    await bearerLogin(email, password);
    return;
  }
  await cookieLogin(email, password);
  if (getUseBothPreference()) {
    try {
      await switchTransport("both");
    } catch {
      // The login itself succeeded; staying on the cookie session is the
      // safe outcome. Settings shows which mode is really active.
    }
  }
}

/** Convert the current session to `cookie` or `both` (the Settings
 * toggle). Refuses up front if this browser can't hold the cookie, so a
 * Safari user is told "unavailable" instead of being silently logged out.
 * The server mints the new session before revoking the old one. */
export async function switchTransport(target: "cookie" | "both"): Promise<void> {
  if (!(await cookiesAvailable())) throw new ApiError(0, "COOKIES_UNAVAILABLE");
  const response = await apiRequest("/api/identity/session/transport", {
    method: "POST",
    body: JSON.stringify({ transport: target }),
  });
  const body = (await response.json()) as { transport: "cookie" | "both"; access_token?: string };
  // The old bearer pair (if any) was revoked server-side in that request.
  setRefreshToken(null);
  if (body.transport === "both" && body.access_token) {
    setAuthToken(body.access_token, false); // memory only
  } else {
    setAuthToken(null);
  }
  setTransport(body.transport);
}

export async function logout(): Promise<void> {
  try {
    await apiRequest("/api/identity/logout", { method: "POST" });
  } finally {
    // Same reasoning as `store/auth.ts`'s own `finally`: an access
    // token that's already dead server-side (or a request that failed
    // outright) still shouldn't be kept client-side — there's no path
    // where holding onto either token locally after this call is the
    // right fallback.
    clearTokens();
  }
}

// --- Not live yet (Stage 5, "queued") ---

export async function requestPasswordReset(email: string): Promise<void> {
  await apiRequest("/api/identity/password-reset/request", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function confirmPasswordReset(token: string, password: string): Promise<void> {
  await apiRequest("/api/identity/password-reset/confirm", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
}

// --- Not live yet (Stage 4, "queued") ---

export async function confirmVerifyEmail(token: string): Promise<void> {
  await apiRequest("/api/identity/verify-email/confirm", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}
