import { resolve } from "node:path";

/**
 * Candidate directories to look for the backend's project-local Python
 * virtualenv in, in priority order — used by `generate-licenses.mjs`'s
 * `readInstalledPyMeta` to find real installed package metadata instead
 * of falling back to a PyPI lookup (`licenseSource: "pypi"`,
 * `resolved: false`) for every backend package.
 *
 * Two real layouts this project's own contributors actually use, not
 * just the one this script originally assumed:
 *   - venv colocated with `pyproject.toml` (`Backend/.venv` or
 *     `Backend/venv`) — checked first, since it's the more specific
 *     location and shouldn't be shadowed by a root-level venv if a
 *     contributor somehow has both.
 *   - venv at the monorepo root (`<repo-root>/.venv` or
 *     `<repo-root>/venv`) — e.g. `~/Documents/Projects/main-application/
 *     .venv` for a contributor who runs `python -m venv .venv` from the
 *     clone's root rather than from `Source-code/Backend/`. This is the
 *     layout that was silently producing `resolved: false` for every
 *     backend package (not just newly-added ones) on the Acknowledgements
 *     page before this existed — the original two-path check never
 *     looked here at all.
 * `BACKEND_VENV` (an explicit env var) always wins when set, for any
 * layout neither guess covers.
 *
 * No fs, no network — pure function, unit-testable, same convention as
 * `py-license.mjs` in this directory. The caller (`generate-licenses.mjs`)
 * does the actual `existsSync` check against each candidate in order.
 *
 * @param {string} backendRoot - absolute path to `Source-code/Backend`.
 * @param {{env?: Record<string, string | undefined>}} [options]
 * @returns {string[]} absolute candidate paths, in the order to try them.
 */
export function pyVenvCandidates(backendRoot, { env = process.env } = {}) {
  // `Source-code/Backend/../..` is the monorepo root, independent of
  // where this script itself lives (Source-code/Frontend) — computed
  // from `backendRoot`, not `import.meta.url`, so it stays correct if
  // either directory ever moves relative to the other.
  const repoRoot = resolve(backendRoot, "..", "..");

  const candidates = [];
  if (env.BACKEND_VENV) candidates.push(env.BACKEND_VENV);
  candidates.push(
    resolve(backendRoot, ".venv"),
    resolve(backendRoot, "venv"),
    resolve(repoRoot, ".venv"),
    resolve(repoRoot, "venv"),
  );
  return candidates;
}
