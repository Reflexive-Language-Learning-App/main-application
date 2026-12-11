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
 *
 * Backend (`../Backend/pyproject.toml`): this app is one product shipped as
 * two runtimes, and "what this app ships with" isn't just the browser
 * bundle — fastapi, sqlalchemy, etc. run in production every bit as much
 * as any npm package here, so leaving them off this page was simply wrong,
 * not a frontend/backend scoping choice. There's no `node_modules`-style
 * installed-metadata directory to read from without a project-local Python
 * environment, so each backend package is first resolved against
 * `Backend/.venv`'s installed dist-info (when that venv exists — e.g. in
 * CI or a dev machine that's run the backend) for its real installed
 * version/license, the same "read what's actually installed" rule the npm
 * side already follows; `resolved: false` (same flag the npm side already
 * has for an unresolved package, and the page already renders "(not
 * installed locally)" for) covers a plain checkout with no backend venv.
 * The *name* and *requested* version — the one thing the declared
 * dependency list in `pyproject.toml` itself can state honestly either
 * way — still shows up regardless, which is the whole point: better an
 * unresolved real package than an invisible one.
 */
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

import { extractDependencyArray, parsePep508 } from "./lib/pep508.mjs";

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

// --- Backend (Python) dependencies -----------------------------------
const backendRoot = resolve(root, "..", "Backend");
const pyprojectPath = resolve(backendRoot, "pyproject.toml");

function readInstalledPyMeta(name) {
  // Only a project-local venv is trusted here — never the system/global
  // Python — so this can't report some unrelated package of the same
  // name that happens to be installed elsewhere on the machine.
  for (const venvDir of [".venv", "venv"]) {
    const sitePkgGlob = resolve(backendRoot, venvDir);
    if (!existsSync(sitePkgGlob)) continue;
    try {
      const output = execFileSync(
        process.platform === "win32"
          ? resolve(sitePkgGlob, "Scripts", "python.exe")
          : resolve(sitePkgGlob, "bin", "python3"),
        [
          "-c",
          "import importlib.metadata as m, json, sys; " +
            "d = m.metadata(sys.argv[1]); " +
            "print(json.dumps({'version': d.get('Version'), 'license': d.get('License'), " +
            "'homepage': d.get('Home-page') or d.get('Project-URL')}))",
          name,
        ],
        { encoding: "utf-8", stdio: ["ignore", "pipe", "ignore"] },
      );
      const meta = JSON.parse(output);
      return {
        version: meta.version ?? null,
        // PEP 621 projects commonly leave the legacy `License` metadata
        // field blank and declare it as a `License :: OSI Approved :: ...`
        // classifier instead — importlib.metadata doesn't fold that in
        // for us, so an empty string here is genuinely "not stated",
        // same as the npm side's `UNKNOWN`.
        license: meta.license || "UNKNOWN",
        homepage: meta.homepage ?? null,
      };
    } catch {
      continue;
    }
  }
  return null;
}

if (existsSync(pyprojectPath)) {
  const toml = readFileSync(pyprojectPath, "utf-8");
  const backendGroups = includeDev
    ? {
        "python-dependencies": extractDependencyArray(toml, "dependencies"),
        "python-devDependencies": extractDependencyArray(toml, "dev"),
      }
    : { "python-dependencies": extractDependencyArray(toml, "dependencies") };

  for (const [group, specs] of Object.entries(backendGroups)) {
    for (const spec of specs.sort()) {
      const { name, requested } = parsePep508(spec);
      const meta = readInstalledPyMeta(name);
      packages.push({
        name,
        requested: requested || "(unpinned)",
        group,
        version: meta?.version ?? null,
        license: meta?.license ?? "UNKNOWN",
        homepage: meta?.homepage ?? null,
        resolved: meta !== null,
      });
    }
  }
} else {
  console.warn(`No pyproject.toml at ${pyprojectPath} — skipping backend packages.`);
}

const manifest = {
  generatedAt: new Date().toISOString(),
  app: { name: pkg.name, version: pkg.version },
  packages,
};

const outPath = resolve(root, "public", "licenses.json");
writeFileSync(outPath, JSON.stringify(manifest, null, 2) + "\n");
console.log(`Wrote ${packages.length} package(s) to ${outPath}`);
