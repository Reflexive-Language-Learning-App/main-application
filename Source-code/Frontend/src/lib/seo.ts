import type { RouteLocationNormalized } from "vue-router";

export const HOME_TITLE = "Reflexive: Learn Spanish words and recall them faster";

// Only these pages belong in search results; keep in step with the sitemap
// in `vite.config.ts`. Everything else is private or a one-off account step.
const INDEXABLE = new Set(["intro", "register"]);

function upsert(selector: string, tag: "meta" | "link", attrs: Record<string, string>) {
  let element = document.head.querySelector(selector);
  if (!element) element = document.head.appendChild(document.createElement(tag));
  for (const [name, value] of Object.entries(attrs)) element.setAttribute(name, value);
}

export function applySeo(to: Pick<RouteLocationNormalized, "name" | "path">) {
  const indexable = INDEXABLE.has(String(to.name));
  upsert('meta[name="robots"]', "meta", { name: "robots", content: indexable ? "index, follow" : "noindex" });

  // `og:url` exists only when the build knew the site's address.
  const site = document.head.querySelector('meta[property="og:url"]')?.getAttribute("content");
  if (site && indexable) {
    upsert('link[rel="canonical"]', "link", { rel: "canonical", href: new URL(to.path, site).href });
  } else {
    document.head.querySelector('link[rel="canonical"]')?.remove();
  }
}
