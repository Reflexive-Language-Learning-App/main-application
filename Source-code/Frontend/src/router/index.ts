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
      {
        path: "settings",
        name: "settings",
        component: () => import("@/views/settings/SettingsView.vue"),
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

export default router;
