/**
 * `login-and-sessions.md` §8: one `beforeEach`, written once, not
 * reimplemented per view. No individual view decides its own
 * authorization.
 *
 * Only two states are handled (`meta.public` or not) — the doc's own
 * §8 note that guest mode needs a third (`guestAllowed`) state doesn't
 * apply yet, since guest mode is Stage 8 ("queued"), not built.
 */
import type { NavigationGuardWithThis } from "vue-router";

import { useAuthStore } from "@/store/auth";

export const authGuard: NavigationGuardWithThis<undefined> = (to) => {
  const auth = useAuthStore();

  if (!to.meta.public && !auth.isAuthenticated) {
    return { name: "login", query: { redirect: to.fullPath } };
  }

  if (to.meta.authOnly && auth.isAuthenticated) {
    return { name: "home" };
  }

  return true;
};
