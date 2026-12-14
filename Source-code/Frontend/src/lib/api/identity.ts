/**
 * Typed client for `/api/identity/*`.
 *
 * `register`, `login`, and `logout` hit real, mounted routes — Stage 1 of
 * `Documentation/Implementation/Identity & Auth — Initial Implementation
 * on fastapi-users.md` is the only stage marked "done" as of this build.
 *
 * `requestPasswordReset`, `confirmPasswordReset` (Stage 5) and
 * `confirmVerifyEmail` (Stage 4) are live too, on the paths §5's
 * wire-contract table commits the backend to. Per §7 ("Known
 * Deviations"), both reset and verify use a stateless, single-use *link
 * token* (fastapi-users' default), not the original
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
  type SessionTransport,
} from "./client";

export interface AuthUser {
  id: string;
  email: string;
  is_verified: boolean;
}

export interface SessionInfo {
  email: string;
  transport: SessionTransport;
}

/** `GET /api/identity/session` (`session.py`): who the live session
 * belongs to and which transport it's actually on, read back rather than
 * assumed — same reasoning as `login()`'s `getTransport()` call below.
 * `null` means no live session: `current_user_token` 401s the same way any
 * other protected route does, not a special "no session" body. By the
 * time that 401 reaches here, `apiRequest` has already tried the matching
 * refresh for whichever transport is in play (§13's reload gap fix), so
 * `null` reflects a session that's actually gone, not one `client.ts`
 * merely forgot across a reload. */
export async function getSession(): Promise<SessionInfo | null> {
  try {
    const response = await apiRequest("/api/identity/session");
    return (await response.json()) as SessionInfo;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) return null;
    throw err;
  }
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

// --- Stage 5 (live 2026-12-11): request → 202 always; confirm → 204 ---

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

// --- Stage 4 (live): email verification -----------------------------------

export async function requestVerifyEmail(email: string): Promise<void> {
  await apiRequest("/api/identity/verify-email/send", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function confirmVerifyEmail(token: string): Promise<void> {
  await apiRequest("/api/identity/verify-email/confirm", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

// --- Stage 6 (live 2026-12-11): account lifecycle, `account.py` -----------
//
// All four require the live session's own transport to keep working
// (bearer/cookie/both, §13) and — except `logoutAll`, which only ever
// *reduces* access — the caller's current password, because a stolen
// session alone must not be enough to take the account over (see
// `account.py`'s module docstring).

/** `GET /users/me` — also what the Settings views use to show the current
 * email without trusting a possibly-stale copy in the auth store. */
export async function getMe(): Promise<AuthUser> {
  const response = await apiRequest("/api/identity/users/me");
  return (await response.json()) as AuthUser;
}

/** `PATCH /users/me`. On success the account's `is_verified` resets and a
 * new verification email goes to the new address (`account.py`); the
 * caller's own session is untouched (only `changePassword` reissues it). */
export async function changeEmail(email: string, currentPassword: string): Promise<AuthUser> {
  const response = await apiRequest("/api/identity/users/me", {
    method: "PATCH",
    body: JSON.stringify({ email, current_password: currentPassword }),
  });
  return (await response.json()) as AuthUser;
}

/** `POST /users/me/password`. Ends every session for this account,
 * including the one making the call, then hands back a *fresh* session in
 * the same transport — the caller stays signed in on this device only. */
export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  await apiRequest("/api/identity/users/me/password", {
    method: "POST",
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
}

/** `DELETE /users/me` — deactivates the account (`is_active = false`) and
 * revokes every session; there is no hard delete yet (open decision #7).
 * The caller is treated as logged out locally the same way `logout()` is. */
export async function deactivateAccount(currentPassword: string): Promise<void> {
  await apiRequest("/api/identity/users/me", {
    method: "DELETE",
    body: JSON.stringify({ current_password: currentPassword }),
  });
}

/** `POST /logout-all` — revokes every session for this account, the
 * caller's included, so the caller ends up logged out here too. */
export async function logoutAll(): Promise<void> {
  await apiRequest("/api/identity/logout-all", { method: "POST" });
}
