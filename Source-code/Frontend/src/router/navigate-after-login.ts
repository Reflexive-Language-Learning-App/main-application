import type { Router } from "vue-router";

/**
 * The guard (`router/guards.ts`) sends an unauthenticated visitor to
 * `/auth/login?redirect=<path>`. On success, send them back there
 * instead of always to `/` — otherwise a deep link they followed while
 * logged out is lost the moment they log in.
 *
 * `//host/path` is rejected: it starts with `/` but is a protocol-relative
 * URL, the classic open-redirect shape for a `?redirect=` parameter.
 */
export async function navigateAfterLogin(router: Router, redirect: unknown): Promise<void> {
  if (typeof redirect === "string" && redirect.startsWith("/") && !redirect.startsWith("//")) {
    await router.replace(redirect);
    return;
  }
  await router.replace({ name: "home" });
}
