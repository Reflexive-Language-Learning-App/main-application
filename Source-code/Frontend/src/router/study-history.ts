import type { Router } from "vue-router";

// A shortcut or Resume link can skip ancestors. Supply only missing entries,
// leaving reloads, Forward traversal and platform exit at Home alone.
export function installStudyHistory(router: Router) {
  router.afterEach((to, from, failure) => {
    if (failure) return;
    if (to.name === "arena" && !router.options.history.state.back && !from.name) {
      router.options.history.replace(router.resolve({ name: "home" }).fullPath);
      router.options.history.push(to.fullPath);
    }
    if (to.name !== "study" || from.name === "study") return;
    const history = router.options.history;
    const home = router.resolve({ name: "home" }).fullPath;
    const library = router.resolve({ name: "study", query: { language: to.query.language } }).fullPath;
    const child = Boolean(to.query.topic || to.query.view === "review" || to.query.view === "words" || to.query.view === "sentences");
    const back = history.state.back;
    if (typeof back === "string" && router.resolve(back).name === "study") return;
    if (back === home && !child) return;
    if (!history.state.back || from.name === "login") {
      history.replace(home);
      history.push(library);
    } else if (child) {
      history.replace(library);
    }
    if (to.query.topic && to.query.view) {
      const query = { language: to.query.language, topic: to.query.returnTo || to.query.topic };
      history.push(router.resolve({ name: "study", query }).fullPath);
      if (to.query.returnTo) history.push(router.resolve({
        name: "study", query: { ...query, view: "sentences" },
      }).fullPath);
    }
    if (child) history.push(to.fullPath);
  });
}
