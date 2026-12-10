/**
 * Session state. `login-and-sessions.md` §10 names this file
 * `store/auth.ts`; this repo's own `store/` (singular) convention —
 * see `Source-code/Frontend/README.md` — wins over that doc's own
 * `stores/` where the two differ.
 *
 * `status` starts `"unknown"` and becomes `"authenticated"` either from
 * an explicit login/register *in this tab*, or from `ensureHydrated()`
 * resolving a live session left over from before a reload — a hard
 * refresh no longer pins `status` at `"unknown"` the way it used to.
 * `ensureHydrated()` is what the router guard (`router/guards.ts`) now
 * awaits before deciding on the *first* navigation after a reload.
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

/** One in-flight `ensureHydrated()` call per store *instance*, not per
 * module — keyed by the store object itself so a fresh `createPinia()`
 * (a new reload in the app, or a new test) never sees another instance's
 * promise. Kept outside Pinia's reactive `state` on purpose: a `Promise`
 * has no business going through Vue's reactivity proxy, and nothing here
 * needs to be reactive — only awaited once. */
const hydrating = new WeakMap<object, Promise<void>>();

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

    /** Ask `GET /api/identity/session` whether the browser still carries
     * a live session from before a reload, exactly once per app load.
     * A no-op once `status` has left `"unknown"` — by an explicit
     * login/register, by a previous call finishing, or because the
     * caller (`router/guards.ts`) already awaited one. Concurrent calls
     * while still `"unknown"` share the one in-flight request rather
     * than each firing their own `GET /session`.
     *
     * Never throws: a network failure here has no cookie/token to fall
     * back on (that retry already happened inside `apiRequest`), so it's
     * treated the same as "no session" — stuck on `"unknown"` forever
     * would wedge the guard, whereas landing on `/login` is always
     * recoverable. */
    ensureHydrated(): Promise<void> {
      if (this.status !== "unknown") return Promise.resolve();

      const inFlight = hydrating.get(this);
      if (inFlight) return inFlight;

      const promise = (async () => {
        try {
          const session = await identityApi.getSession();
          if (session) {
            this.status = "authenticated";
            this.email = session.email;
            this.transport = session.transport;
          } else {
            this.status = "unauthenticated";
          }
        } catch {
          this.status = "unauthenticated";
        } finally {
          hydrating.delete(this);
        }
      })();

      hydrating.set(this, promise);
      return promise;
    },

    /** The "use both" toggle. Remembers the choice per browser so the next
     * login starts in the same mode; throws (leaving state untouched) if
     * the switch fails, e.g. `COOKIES_UNAVAILABLE`. */
    async setUseBoth(enabled: boolean) {
      await identityApi.switchTransport(enabled ? "both" : "cookie");
      setUseBothPreference(enabled);
      this.transport = getTransport();
    },

    /** Stage 6 email change. Throws (leaving `email` untouched) on a wrong
     * password or a taken address; the caller's own session is untouched
     * either way, so `transport` needs no update here. */
    async changeEmail(newEmail: string, currentPassword: string) {
      const user = await identityApi.changeEmail(newEmail, currentPassword);
      this.email = user.email;
    },

    /** Stage 6 password change. The backend ends every session for this
     * account (including this one) and hands back a fresh one in the same
     * transport, so — unlike `changeEmail` — this one call is what keeps
     * the *caller* signed in; nothing here needs a follow-up `login()`. */
    async changePassword(currentPassword: string, newPassword: string) {
      await identityApi.changePassword(currentPassword, newPassword);
    },

    /** Stage 6 deactivation. Ends every session for the account, this one
     * included, so local state is cleared the same way `logout()` clears
     * it — there's no session left here to keep calling "authenticated". */
    async deactivateAccount(currentPassword: string) {
      await identityApi.deactivateAccount(currentPassword);
      this.status = "unauthenticated";
      this.email = null;
      this.transport = null;
    },

    /** Stage 6 "sign out everywhere". Revokes every session for the
     * account, the caller's included (`account.py`'s `logout-all`), so —
     * same reasoning as `deactivateAccount` — local state clears too. */
    async signOutEverywhere() {
      await identityApi.logoutAll();
      this.status = "unauthenticated";
      this.email = null;
      this.transport = null;
    },
  },
});
