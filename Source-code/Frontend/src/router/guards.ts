/**
 * `login-and-sessions.md` §8: one `beforeEach`, written once, not
 * reimplemented per view. No individual view decides its own
 * authorization.
 *
 * Only two states are handled (`meta.public` or not) — the doc's own
 * §8 note that guest mode needs a third (`guestAllowed`) state doesn't
 * apply yet, since guest mode is Stage 8 ("queued"), not built.
 *
 * Async now (vue-router awaits a guard's return either way —
 * `_Awaitable<NavigationGuardReturn>`): the first navigation after a
 * reload finds `status` still `"unknown"`, and the guard has to know
 * which way that resolves — a stale `/login` bounce for a genuinely
 * live session, or a stale pass-through for a genuinely dead one —
 * before it can answer either check below. `ensureHydrated()` is a
 * no-op `Promise.resolve()` once `status` has already settled, so this
 * `await` costs nothing on every navigation after the first.
 */
import type { NavigationGuardWithThis } from "vue-router";

import { useAuthStore } from "@/store/auth";

export const authGuard: NavigationGuardWithThis<undefined> = async (to) => {
  const auth = useAuthStore();
  await auth.ensureHydrated();

  if (!to.meta.public && !auth.isAuthenticated) {
    return { name: "login", query: { redirect: to.fullPath } };
  }

  if (to.meta.authOnly && auth.isAuthenticated) {
    return { name: "home" };
  }

  return true;
};
