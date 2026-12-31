import { installStudyHistory } from "./study-history";
import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

import AppLayout from "@/layouts/AppLayout.vue";
import AuthLayout from "@/layouts/AuthLayout.vue";

import { authGuard } from "./guards";

// Views are lazy-loaded so the intro/login path doesn't ship every screen.
// Access rules live in `meta` (see route-meta.d.ts) and are enforced in one
// place, `authGuard` — no view decides its own authorization.
const routes: RouteRecordRaw[] = [
  {
    path: "/",
    name: "intro",
    component: () => import("@/views/marketing/IntroView.vue"),
    meta: { public: true, authOnly: true },
  },
  {
    path: "/auth",
    redirect: { name: "login" },
    component: AuthLayout,
    meta: { public: true },
    children: [
      {
        path: "login",
        name: "login",
        component: () => import("@/views/identity/LoginView.vue"),
        meta: { public: true, authOnly: true },
      },
      {
        path: "register",
        name: "register",
        component: () => import("@/views/identity/RegisterView.vue"),
        meta: { public: true, authOnly: true },
      },
      {
        path: "forgot-password",
        name: "forgot-password",
        component: () => import("@/views/identity/ForgotPasswordView.vue"),
        meta: { public: true, authOnly: true },
      },
      {
        path: "reset-password",
        name: "reset-password",
        component: () => import("@/views/identity/ResetPasswordView.vue"),
        meta: { public: true },
      },
      {
        path: "verify-email",
        name: "verify-email",
        component: () => import("@/views/identity/VerifyEmailView.vue"),
        meta: { public: true },
      },
      {
        path: "check-email",
        name: "check-email",
        component: () => import("@/views/identity/CheckEmailView.vue"),
        meta: { public: true },
      },
    ],
  },
  {
    path: "/app",
    component: AppLayout,
    children: [
      { path: "", name: "home", component: () => import("@/views/home/HomeView.vue") },
      { path: "study", name: "study", component: () => import("@/views/immersion/ImmersionView.vue") },
      { path: "arena", name: "arena", props: { connected: true }, component: () => import("@/views/arena/ArenaView.vue") },
      {
        // `SettingsLayout` renders the sidebar + <RouterView/> for one
        // bucket at a time (Account, Security, Notifications, Privacy,
        // Appearance, About) — see that file's own header comment. The
        // bare path redirects to the first bucket so `{ name: "settings" }`
        // links elsewhere (this file's nav above, HomeView's "Manage
        // account" link) keep resolving to something renderable instead
        // of a layout with an empty <RouterView/>.
        path: "settings",
        name: "settings",
        component: () => import("@/views/settings/SettingsLayout.vue"),
        redirect: { name: "settings-account" },
        children: [
          {
            path: "account",
            name: "settings-account",
            component: () => import("@/views/settings/AccountProfileView.vue"),
          },
          {
            path: "language",
            name: "settings-language",
            component: () => import("@/views/settings/LanguageView.vue"),
          },
          {
            path: "security",
            name: "settings-security",
            component: () => import("@/views/settings/SecurityLoginView.vue"),
          },
          {
            path: "notifications",
            name: "settings-notifications",
            component: () => import("@/views/settings/NotificationsView.vue"),
          },
          {
            path: "privacy",
            name: "settings-privacy",
            component: () => import("@/views/settings/PrivacyDataView.vue"),
          },
          {
            path: "appearance",
            name: "settings-appearance",
            component: () => import("@/views/settings/AppearanceView.vue"),
          },
          {
            path: "about",
            name: "settings-about",
            component: () => import("@/views/settings/AboutView.vue"),
          },
          {
            path: "about/privacy",
            name: "settings-about-privacy",
            component: () => import("@/views/settings/AboutPrivacyPolicyView.vue"),
          },
          {
            path: "about/terms",
            name: "settings-about-terms",
            component: () => import("@/views/settings/AboutTermsView.vue"),
          },
          {
            path: "about/acknowledgements",
            name: "settings-about-acknowledgements",
            component: () => import("@/views/settings/AboutAcknowledgementsView.vue"),
          },
        ],
      },
    ],
  },
  {
    path: "/:pathMatch(.*)*",
    name: "not-found",
    component: () => import("@/views/not-found/NotFoundView.vue"),
    meta: { public: true },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach(authGuard);
installStudyHistory(router);

export default router;
