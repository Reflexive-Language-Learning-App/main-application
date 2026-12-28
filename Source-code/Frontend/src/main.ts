import { guardRefresh } from "./standalone";
import { createPinia } from "pinia";
import { createApp } from "vue";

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
