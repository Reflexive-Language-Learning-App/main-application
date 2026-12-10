#!/usr/bin/env node
/**
 * Generates `public/licenses.json` — the data the About → Acknowledgements
 * page fetches at runtime (`fetch("/licenses.json")`).
 *
 * This is "dynamic" in the sense the Settings redesign asked for: it reads
 * the `license`/`version` fields out of each dependency's own installed
 * `package.json` under `node_modules/` rather than anyone hand-typing a
 * list, so it can't drift from what's actually shipped. A browser bundle
 * has no way to introspect `node_modules` itself (that directory never
 * ships), so the closest honest "dynamic" available here is: regenerate
 * this file from the real installed tree each build, and have the page
 * fetch it as data rather than importing it, so it isn't baked into the
 * JS bundle.
 *
 * Run via `npm run licenses` (see package.json) — wired into `build` too,
 * so `public/licenses.json` can't go stale relative to a shipped build.
 *
 * Only `dependencies` (what actually ships to the browser) are included by
 * default; pass `--dev` to also list `devDependencies` (build/test tooling,
 * never shipped) for a developer who wants the full picture.
 */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const pkg = JSON.parse(readFileSync(resolve(root, "package.json"), "utf-8"));

const includeDev = process.argv.includes("--dev");
const groups = includeDev
  ? { dependencies: pkg.dependencies ?? {}, devDependencies: pkg.devDependencies ?? {} }
  : { dependencies: pkg.dependencies ?? {} };

function readInstalledMeta(name) {
  const pkgJsonPath = resolve(root, "node_modules", name, "package.json");
  if (!existsSync(pkgJsonPath)) return null;
  try {
    const meta = JSON.parse(readFileSync(pkgJsonPath, "utf-8"));
    let license = meta.license ?? null;
    if (!license && Array.isArray(meta.licenses) && meta.licenses.length > 0) {
      // Some older packages use the deprecated `licenses: [{type}]` array
      // shape instead of a single `license` string.
      license = meta.licenses.map((l) => l.type).join(" OR ");
    }
    return {
      version: meta.version ?? null,
      license: license ?? "UNKNOWN",
      homepage: meta.homepage ?? (typeof meta.repository === "string" ? meta.repository : meta.repository?.url) ?? null,
    };
  } catch {
    return null;
  }
}

const packages = [];
for (const [group, deps] of Object.entries(groups)) {
  for (const name of Object.keys(deps).sort()) {
    const meta = readInstalledMeta(name);
    packages.push({
      name,
      requested: deps[name],
      group,
      version: meta?.version ?? null,
      license: meta?.license ?? "UNKNOWN",
      homepage: meta?.homepage ?? null,
      resolved: meta !== null,
    });
  }
}

const manifest = {
  generatedAt: new Date().toISOString(),
  app: { name: pkg.name, version: pkg.version },
  packages,
};

const outPath = resolve(root, "public", "licenses.json");
writeFileSync(outPath, JSON.stringify(manifest, null, 2) + "\n");
console.log(`Wrote ${packages.length} package(s) to ${outPath}`);
