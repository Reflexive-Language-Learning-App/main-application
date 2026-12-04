import { fileURLToPath, URL } from "node:url";

import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

// PWA plugin, Tailwind, and env-driven API base URL are added once the
// corresponding Proposal items settle — see
// Documentation/Foundational/tech_stack.md §2.1 and §2.5.
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
});
