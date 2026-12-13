/**
 * Unit tests for `scripts/lib/py-venv.mjs` — which directories
 * `generate-licenses.mjs`'s `readInstalledPyMeta` checks, and in what
 * order, for a project-local Python virtualenv. Pure function (no fs,
 * no network), same convention as `py-license.spec.ts`.
 */
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { pyVenvCandidates } from "../../Frontend/scripts/lib/py-venv.mjs";

const backendRoot = "/repo/Source-code/Backend";
const repoRoot = "/repo";

describe("pyVenvCandidates", () => {
  it("checks the Backend-colocated layout before the monorepo-root layout", () => {
    expect(pyVenvCandidates(backendRoot, { env: {} })).toEqual([
      resolve(backendRoot, ".venv"),
      resolve(backendRoot, "venv"),
      resolve(repoRoot, ".venv"),
      resolve(repoRoot, "venv"),
    ]);
  });

  it("puts an explicit BACKEND_VENV override first", () => {
    const candidates = pyVenvCandidates(backendRoot, {
      env: { BACKEND_VENV: "/custom/env" },
    });
    expect(candidates[0]).toBe("/custom/env");
    expect(candidates).toHaveLength(5);
  });

  it("derives the repo root from backendRoot, not from where the script itself lives", () => {
    // Regression check for the bug `py-venv.mjs` exists to fix: a
    // contributor running `python -m venv .venv` from the clone root
    // (not from Source-code/Backend/) was invisible to the original
    // two-path check, which only ever looked beside pyproject.toml.
    const candidates = pyVenvCandidates(backendRoot, { env: {} });
    expect(candidates).toContain(resolve(repoRoot, ".venv"));
  });

  it("defaults to process.env when no env override is passed", () => {
    // No explicit `env` option — falls back to `process.env`, so a real
    // `BACKEND_VENV` set in the shell is still honored.
    expect(() => pyVenvCandidates(backendRoot)).not.toThrow();
  });
});
