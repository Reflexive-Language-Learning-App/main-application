import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

// No views exist yet. Routes are added per Track A (Immersion) and
// Track B (Reflex Arena) as their Implementation stages land.
const routes: RouteRecordRaw[] = [];

export default createRouter({
  history: createWebHistory(),
  routes,
});
