import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));

// PWA plugin is added once its corresponding Proposal item settles —
// see Documentation/Foundational/tech_stack.md §2.1.
//
// Tailwind v4 (Implementation/.../Identity & Auth doc, "speed-oriented
// additions" list): the Vite plugin needs no separate config file —
// `src/style.css`'s `@import "tailwindcss"` is the only other wiring.
export default defineConfig({
  plugins: [vue(), tailwindcss()],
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
