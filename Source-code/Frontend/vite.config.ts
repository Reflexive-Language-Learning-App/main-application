import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";
import type { Plugin } from "vite";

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

/**
 * Crawlers and link previews need absolute URLs, so the site's address comes
 * from `VITE_SITE_URL`, or Vercel's production domain. Without either, the
 * address-dependent tags and the sitemap are left out rather than guessed.
 */
function seo(): Plugin {
  const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL;
  const address = process.env.VITE_SITE_URL || (vercel ? `https://${vercel}` : "");
  const site = address ? new URL("/", address).href : "";

  return {
    name: "reflexive-seo",
    apply: "build",
    transformIndexHtml() {
      if (!site) return [];
      const meta = (key: "property" | "name", id: string, content: string) =>
        ({ tag: "meta", attrs: { [key]: id, content }, injectTo: "head" as const });
      return [
        meta("property", "og:url", site),
        meta("property", "og:image", `${site}og-image.png`),
        meta("property", "og:image:width", "1200"),
        meta("property", "og:image:height", "630"),
        meta("property", "og:image:alt", "Reflexive: learn Spanish words, recall them faster"),
        meta("name", "twitter:image", `${site}og-image.png`),
      ];
    },
    generateBundle() {
      const robots = ["User-agent: *", "Allow: /"];
      if (site) {
        robots.push(`Sitemap: ${site}sitemap.xml`);
        const urls = ["", "auth/register"].map((path) => `  <url><loc>${site}${path}</loc></url>`);
        this.emitFile({
          type: "asset",
          fileName: "sitemap.xml",
          source: `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join("\n")}\n</urlset>\n`,
        });
      }
      this.emitFile({ type: "asset", fileName: "robots.txt", source: robots.join("\n") + "\n" });
    },
  };
}

// Tailwind v4 (Implementation/.../Identity & Auth doc, "speed-oriented
// additions" list): the Vite plugin needs no separate config file —
// `src/style.css`'s `@import "tailwindcss"` is the only other wiring.
export default defineConfig({
  plugins: [
    vue(), tailwindcss(), seo(),
    VitePWA({
      // Keep updates waiting until every client closes. Never reload a live exercise.
      injectRegister: "script",
      registerType: "prompt",
      manifest: {
        id: "/",
        name: "Reflexive Language Learning",
        short_name: "Reflexive",
        description: "Study Spanish by topic, review vocabulary and practise timed recall.",
        lang: "en",
        scope: "/",
        start_url: "/app",
        display: "standalone",
        background_color: "#141a33",
        theme_color: "#141a33",
        icons: [
          { src: "/icons/reflexive-192.png", sizes: "192x192", type: "image/png" },
          { src: "/icons/reflexive-512.png", sizes: "512x512", type: "image/png" },
          { src: "/icons/reflexive-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
        shortcuts: [
          ["Resume lesson", "/app/study?resume=1", "resume"],
          ["Review", "/app/study?view=review", "review"],
          ["Topic library", "/app/study?library=1", "topics"],
          ["Reflex Arena", "/app/arena", "arena"],
        ].map(([name, url, icon]) => ({
          name, url, icons: [{ src: `/icons/${icon}.png`, sizes: "96x96", type: "image/png" }],
        })),
      },
      workbox: {
        globPatterns: ["assets/**/*.{js,css,jpg,woff2}", "icons/*.{png,svg}", "offline.html"],
        navigateFallback: null,
        cleanupOutdatedCaches: true,
        skipWaiting: false,
        clientsClaim: false,
        runtimeCaching: [{
          // Never intercept account data, API responses, submissions or remote resources.
          urlPattern: ({ request, url }) => request.mode === "navigate" &&
            url.origin === self.location.origin && !/^\/api(?:\/|$)/.test(url.pathname),
          handler: "NetworkOnly",
          options: { precacheFallback: { fallbackURL: "/offline.html" } },
        }],
      },
    }),
  ],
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
