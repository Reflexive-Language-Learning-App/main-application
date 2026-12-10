/**
 * Session state. `login-and-sessions.md` §10 names this file
 * `store/auth.ts`; this repo's own `store/` (singular) convention —
 * see `Source-code/Frontend/README.md` — wins over that doc's own
 * `stores/` where the two differ.
 *
 * `status` still starts `"unknown"` and only becomes `"authenticated"`
 * from an explicit login/register *in this tab* — this store does not
 * yet call anything on app load to ask "is the browser's session still
 * valid?", so a hard refresh while genuinely logged in still resets
 * `status` to `"unknown"` today, and the router guard (`router/
 * guards.ts`) still treats that the same as logged-out.
 *
 * This is no longer blocked on a missing endpoint, though: `GET
 * /api/identity/session` (`session.py`) already answers exactly this —
 * 200 with `{email, transport}` for a live session, 401 otherwise — and
 * `client.ts`'s `apiRequest` already refreshes an expired credential
 * before giving up, for all three transports (the §13 "reload gap" is
 * fixed: `tryCookieRefresh` no longer depends on `transport` surviving a
 * reload). Calling it on boot is a `store`-and-`router` wiring task, not
 * an API gap, and is still open.
 */
import { defineStore } from "pinia";

import * as identityApi from "@/lib/api/identity";
import { getTransport, setUseBothPreference, type SessionTransport } from "@/lib/api/client";

type AuthStatus = "unknown" | "authenticated" | "unauthenticated";

interface AuthState {
  status: AuthStatus;
  email: string | null;
  /** Which transport the live session actually uses (§13). Read back from
   * `client.ts` after login/switch rather than assumed, because `login()`
   * falls back to bearer on its own when cookies are unavailable. */
  transport: SessionTransport | null;
}

export const useAuthStore = defineStore("auth", {
  state: (): AuthState => ({
    status: "unknown",
    email: null,
    transport: null,
  }),

  getters: {
    isAuthenticated: (state) => state.status === "authenticated",
    usesBoth: (state) => state.transport === "both",
  },

  actions: {
    async login(email: string, password: string) {
      await identityApi.login(email, password);
      this.status = "authenticated";
      this.email = email;
      this.transport = getTransport();
    },

    async register(email: string, password: string) {
      // fastapi-users' register router does not also log the caller in —
      // it only creates the account. The view that calls this sends the
      // person to /login afterwards rather than assuming a session exists.
      await identityApi.register(email, password);
    },

    async logout() {
      try {
        await identityApi.logout();
      } finally {
        // Clear local state even if the network call failed (e.g. the
        // cookie was already invalid server-side) — there's no path where
        // staying in "authenticated" locally is the right fallback.
        this.status = "unauthenticated";
        this.email = null;
        this.transport = null;
      }
    },

    /** Can this browser hold a cross-site cookie? Settings uses it to
     * disable the toggle (with a reason) instead of letting it fail. */
    checkCookieSupport(): Promise<boolean> {
      return identityApi.cookiesAvailable();
    },

    /** The "use both" toggle. Remembers the choice per browser so the next
     * login starts in the same mode; throws (leaving state untouched) if
     * the switch fails, e.g. `COOKIES_UNAVAILABLE`. */
    async setUseBoth(enabled: boolean) {
      await identityApi.switchTransport(enabled ? "both" : "cookie");
      setUseBothPreference(enabled);
      this.transport = getTransport();
    },
  },
});
