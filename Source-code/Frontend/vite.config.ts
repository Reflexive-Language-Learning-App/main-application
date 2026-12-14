import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));

// About → "v0.0.1" etc. (`AboutView.vue`): read straight from this
// package's own package.json at build time, same reasoning as the
// licenses/contributors scripts (`scripts/*.mjs`) — one source of truth,
// never a string someone has to remember to bump by hand in two places.
const appVersion = (JSON.parse(readFileSync(here("./package.json"), "utf-8")) as { version: string })
  .version;

/**
 * Identity & Auth Stage 2's cross-site cookie proof (Tests/E2E/) needs
 * this app served over HTTPS on a real hostname — `cookie_secure=True`
 * (Backend `identity/auth.py`) means the browser drops the session
 * cookie outright over plain HTTP, mkcert-trusted or not. Everyday
 * `npm run dev` / `vitest` is untouched: this only activates when both
 * env vars are set, which only the E2E dev script and CI job do.
 */
const httpsCertFile = process.env.VITE_HTTPS_CERT_FILE;
const httpsKeyFile = process.env.VITE_HTTPS_KEY_FILE;
const httpsConfig =
  httpsCertFile && httpsKeyFile
    ? { cert: readFileSync(httpsCertFile), key: readFileSync(httpsKeyFile) }
    : undefined;

// PWA plugin is added once its corresponding Proposal item settles —
// see Documentation/Foundational/tech_stack.md §2.1.
//
// Tailwind v4 (Implementation/.../Identity & Auth doc, "speed-oriented
// additions" list): the Vite plugin needs no separate config file —
// `src/style.css`'s `@import "tailwindcss"` is the only other wiring.
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  define: {
    __APP_VERSION__: JSON.stringify(appVersion),
  },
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
    include: [here("../Tests/Frontend/**/*.{test,spec}.ts").replaceAll("\\", "/")],
    // @vue/test-utils mount() needs a DOM.
    environment: "jsdom",
  },
  server: {
    https: httpsConfig,
    fs: {
      // Specs are loaded from the sibling Tests folder, outside this root.
      allow: [here("..")],
    },
  },
  // `vite preview` serves the real built `dist/` — the E2E suite uses
  // this, not `dev`, to match what Vercel actually ships (prebuilt
  // static assets), not the dev server's on-the-fly transform pipeline.
  preview: {
    https: httpsConfig,
  },
});
