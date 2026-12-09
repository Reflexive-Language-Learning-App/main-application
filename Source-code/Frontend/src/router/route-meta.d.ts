import "vue-router";

declare module "vue-router" {
  interface RouteMeta {
    /** Reachable without an authenticated session. Defaults to false. */
    public?: boolean;
    /** Redirects an already-authenticated visitor away (e.g. /auth/login). */
    authOnly?: boolean;
  }
}
