import { fileURLToPath, URL } from "node:url";

import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));

// PWA plugin, Tailwind, and env-driven API base URL are added once the
// corresponding Proposal items settle — see
// Documentation/Foundational/tech_stack.md §2.1 and §2.5.
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      "@": here("./src"),
    },
    // Tests live in Source-code/Tests/Frontend (a sibling of this folder), so
    // bare imports made from there would not find this folder's node_modules.
    // Dedupe pins every importer, including those specs, to one copy of each.
    dedupe: ["vue", "pinia", "vue-router", "@vue/test-utils"],
  },
  test: {
    // Specs are kept under Source-code/Tests/Frontend, not next to the code.
    include: [here("../Tests/Frontend/**/*.{test,spec}.ts")],
    // @vue/test-utils mount() needs a DOM.
    environment: "jsdom",
  },
  server: {
    fs: {
      // Specs are loaded from the sibling Tests folder, outside this root.
      allow: [here("..")],
    },
  },
});
