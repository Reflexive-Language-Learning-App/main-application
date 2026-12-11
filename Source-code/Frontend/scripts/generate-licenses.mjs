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
 * environment, so each backend package's license is resolved in order:
 *
 *   1. `Backend/.venv` (or `venv`) installed metadata — the real installed
 *      version and license, same "read what's installed" rule as npm.
 *      `licenseSource: "installed"`, `resolved: true`.
 *   2. PyPI's JSON API (`pypi.org/pypi/<name>/json`) — the license of the
 *      latest release. No installed version is known, so `version` stays
 *      null and the page shows the requested spec instead.
 *      `licenseSource: "pypi"`, `resolved: false`.
 *   3. The previous `licenses.json` — if this run is offline, keep the
 *      last known license rather than regressing it to UNKNOWN.
 *      `licenseSource` carried over from that file.
 *   4. Otherwise `UNKNOWN`, `licenseSource: null`.
 *
 * Which metadata field holds the license varies by package age (PEP 639
 * `License-Expression`, classifiers, legacy `License`); see
 * `lib/py-license.mjs`.
 */
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

import { extractDependencyArray, parsePep508 } from "./lib/pep508.mjs";
import { pickPyLicense } from "./lib/py-license.mjs";
import { pyVenvCandidates } from "./lib/py-venv.mjs";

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

// Python one-liner: dump the three license-bearing metadata fields as JSON.
const PY_META_SNIPPET =
  "import importlib.metadata as m, json, sys; d = m.metadata(sys.argv[1]); " +
  "print(json.dumps({'version': d.get('Version'), 'license': d.get('License'), " +
  "'licenseExpression': d.get('License-Expression'), " +
  "'classifiers': d.get_all('Classifier') or [], " +
  "'homepage': d.get('Home-page') or (d.get_all('Project-URL') or [None])[0]}))";

// Python one-liner: load pyproject.toml with the stdlib's own TOML parser
// (tomllib, 3.11+ — this project's own `requires-python`) and dump the
// two dependency arrays this script cares about as JSON. A real TOML
// parser handles a comment line correctly by construction (an
// apostrophe inside a `#...` comment is never a string delimiter to
// it), which is the whole class of bug `extractDependencyArray`'s own
// hand-rolled regex approach was exposed to — see its one remaining
// caller below, kept only as the no-Python-on-PATH fallback.
const PY_TOML_DEPS_SNIPPET =
  "import tomllib, json, sys\n" +
  "with open(sys.argv[1], 'rb') as f:\n" +
  "    data = tomllib.load(f)\n" +
  "project = data.get('project', {})\n" +
  "print(json.dumps({\n" +
  "    'dependencies': project.get('dependencies', []),\n" +
  "    'dev': project.get('optional-dependencies', {}).get('dev', []),\n" +
  "}))\n";

/**
 * Reads `pyproject.toml`'s `[project].dependencies` and
 * `[project.optional-dependencies].dev` arrays via a real TOML parser
 * (Python's stdlib `tomllib`) rather than this file's own regex-based
 * `extractDependencyArray`. Returns `null` (never throws) if neither
 * `python3` nor `python` is on `PATH` or the file doesn't parse, so the
 * caller can fall back to the regex path — correctness when Python is
 * available, which it always will be for a contributor who can also run
 * this app's own backend, degrading gracefully otherwise.
 *
 * @param {string} pyprojectPath
 * @returns {{dependencies: string[], dev: string[]} | null}
 */
function readPyProjectDependenciesViaToml(pyprojectPath) {
  for (const python of ["python3", "python"]) {
    try {
      const output = execFileSync(python, ["-c", PY_TOML_DEPS_SNIPPET, pyprojectPath], {
        encoding: "utf-8",
        stdio: ["ignore", "pipe", "ignore"],
      });
      const parsed = JSON.parse(output);
      return {
        dependencies: Array.isArray(parsed.dependencies) ? parsed.dependencies : [],
        dev: Array.isArray(parsed.dev) ? parsed.dev : [],
      };
    } catch {
      continue;
    }
  }
  return null;
}

function readInstalledPyMeta(name) {
  // Only a project-local venv is trusted here — never the system/global
  // Python — so this can't report some unrelated package of the same
  // name that happens to be installed elsewhere on the machine.
  // Candidates come from `pyVenvCandidates`: both the Backend-colocated
  // and monorepo-root layouts (plus `BACKEND_VENV` override), not just
  // the Backend-colocated one this loop originally assumed — see that
  // module's docstring for why the root-level layout was silently
  // producing `resolved: false` for every backend package before this.
  for (const venv of pyVenvCandidates(backendRoot)) {
    if (!existsSync(venv)) continue;
    try {
      const python =
        process.platform === "win32"
          ? resolve(venv, "Scripts", "python.exe")
          : resolve(venv, "bin", "python3");
      const output = execFileSync(python, ["-c", PY_META_SNIPPET, name], {
        encoding: "utf-8",
        stdio: ["ignore", "pipe", "ignore"],
      });
      const meta = JSON.parse(output);
      return {
        version: meta.version ?? null,
        license: pickPyLicense(meta),
        homepage: meta.homepage?.split(",").pop()?.trim() ?? null,
      };
    } catch {
      continue;
    }
  }
  return null;
}

async function readPyPIMeta(name) {
  try {
    const res = await fetch(`https://pypi.org/pypi/${encodeURIComponent(name)}/json`, {
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) return null;
    const { info } = await res.json();
    return {
      license: pickPyLicense({
        licenseExpression: info.license_expression,
        license: info.license,
        classifiers: info.classifiers,
      }),
      homepage: info.home_page || info.project_urls?.Homepage || info.project_url || null,
    };
  } catch {
    return null; // offline, DNS failure, timeout — fall through to carry-forward
  }
}

const outPath = resolve(root, "public", "licenses.json");
const previous = new Map();
try {
  for (const p of JSON.parse(readFileSync(outPath, "utf-8")).packages ?? []) {
    if (p.license && p.license !== "UNKNOWN") previous.set(`${p.group}\x1f${p.name}`, p);
  }
} catch {
  // No previous file, or unreadable — nothing to carry forward.
}

if (existsSync(pyprojectPath)) {
  // Real TOML parser first (tomllib via subprocess); the regex-based
  // `extractDependencyArray` only runs as a fallback when no Python is
  // on PATH at all, which is the one case tomllib can't cover itself.
  const viaToml = readPyProjectDependenciesViaToml(pyprojectPath);
  const toml = viaToml ? null : readFileSync(pyprojectPath, "utf-8");
  const backendGroups = includeDev
    ? {
        "python-dependencies": viaToml?.dependencies ?? extractDependencyArray(toml, "dependencies"),
        "python-devDependencies": viaToml?.dev ?? extractDependencyArray(toml, "dev"),
      }
    : { "python-dependencies": viaToml?.dependencies ?? extractDependencyArray(toml, "dependencies") };

  for (const [group, specs] of Object.entries(backendGroups)) {
    const parsed = specs.map(parsePep508).sort((a, b) => a.name.localeCompare(b.name));
    // PyPI lookups only for what the venv couldn't answer, in parallel.
    const results = await Promise.all(
      parsed.map(async ({ name, requested }) => {
        const installed = readInstalledPyMeta(name);
        const pypi = installed?.license ? null : await readPyPIMeta(name);
        const prior = previous.get(`${group}\x1f${name}`);

        let license = null;
        let licenseSource = null;
        if (installed?.license) [license, licenseSource] = [installed.license, "installed"];
        else if (pypi?.license) [license, licenseSource] = [pypi.license, "pypi"];
        else if (prior) [license, licenseSource] = [prior.license, prior.licenseSource ?? null];

        return {
          name,
          requested: requested || "(unpinned)",
          group,
          version: installed?.version ?? null,
          license: license ?? "UNKNOWN",
          licenseSource,
          homepage: installed?.homepage ?? pypi?.homepage ?? prior?.homepage ?? null,
          resolved: installed !== null,
        };
      }),
    );
    packages.push(...results);
  }
} else {
  console.warn(`No pyproject.toml at ${pyprojectPath} — skipping backend packages.`);
}

const manifest = {
  generatedAt: new Date().toISOString(),
  app: { name: pkg.name, version: pkg.version },
  packages,
};

writeFileSync(outPath, JSON.stringify(manifest, null, 2) + "\n");
console.log(`Wrote ${packages.length} package(s) to ${outPath}`);
