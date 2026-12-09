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
import { apiRequest } from "./client";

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

// fastapi-users' get_auth_router expects OAuth2PasswordRequestForm —
// form-urlencoded `username`/`password`, not a JSON body. `username` is
// the form field name the library uses even though the value is an email.
export async function login(email: string, password: string): Promise<void> {
  const body = new URLSearchParams({ username: email, password });
  await apiRequest("/api/identity/login", { method: "POST", body });
}

export async function logout(): Promise<void> {
  await apiRequest("/api/identity/logout", { method: "POST" });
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
