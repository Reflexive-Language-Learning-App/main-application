import { syncGuest } from "./lib/api/sentences";
import { useAuthStore } from "./store/auth";
import { clearTokens } from "./lib/api/client";
import { setLearner } from "./lib/immersion/continuity";

import { guardRefresh } from "./standalone";
import { applySeo, HOME_TITLE } from "./lib/seo";
import { createPinia } from "pinia";
import { createApp, watch } from "vue";

import App from "./App.vue";
import router from "./router";
import "./style.css";

const app = createApp(App);

app.use(createPinia());
app.use(router);

app.mount("#app");
window.addEventListener("keydown", (event) => {
  if (!router.currentRoute.value.matched.some((route) => route.name === "arena")) {
    guardRefresh(event);
  }
}, { capture: true });

const auth = useAuthStore();
let expiring = false;
watch(() => auth.email, email => setLearner(email, expiring), { flush: "sync" });
watch(() => auth.isAuthenticated, active => { if (active) void syncGuest()?.catch(() => { /* Retry on practice open. */ }); }, { immediate: true });
window.addEventListener("session-expired", () => {
  const route = router.currentRoute.value;
  if (route.meta.public || !auth.isAuthenticated) return;
  clearTokens();
  expiring = true;
  auth.$patch({ status: "unauthenticated", email: null, transport: null });
  expiring = false;
  void router.replace({ name: "login", query: { redirect: route.fullPath, expired: "1" } });
});
router.afterEach((to, _, failure) => {
  if (failure) return;
  const name = to.name === "study" ? to.query.view === "review" ? "Review" :
    to.query.topic ? "Lesson" : "Learn" : String(to.name ?? "Home").replaceAll("-", " ");
  document.title = to.name === "intro" ? HOME_TITLE : name[0].toUpperCase() + name.slice(1) + " · Reflexive";
  applySeo(to);
});
router.onError(() => window.dispatchEvent(new Event("route-error")));
