/**
 * Picks a short, displayable license identifier out of Python package
 * metadata, used by `generate-licenses.mjs` for backend packages.
 *
 * Python packages state their license in up to three places, and which
 * one is filled depends on the package's age and build tool:
 *
 *   1. `License-Expression` (PEP 639, current) — an SPDX id like "MIT".
 *      Newer releases (fastapi among them) fill ONLY this, leaving the
 *      legacy field blank and dropping license classifiers entirely.
 *   2. `Classifier: License :: OSI Approved :: <name>` — older but common.
 *   3. `License` (legacy free text) — sometimes "MIT", sometimes the whole
 *      license text pasted in, which is useless as a heading.
 *
 * Checked in that order; the legacy field is used only when it looks like
 * a short identifier. Same input shape for an installed dist (venv) and
 * PyPI's JSON API, so both sources share one rule.
 *
 * No fs, no network — pure function, unit-testable.
 */

const CLASSIFIER_TO_SPDX = {
  "MIT License": "MIT",
  "BSD License": "BSD",
  "Apache Software License": "Apache-2.0",
  "ISC License (ISCL)": "ISC",
  "Python Software Foundation License": "PSF-2.0",
  "Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
  "GNU Lesser General Public License v3 (LGPLv3)": "LGPL-3.0",
  "GNU General Public License v3 (GPLv3)": "GPL-3.0",
};

/**
 * @param {{licenseExpression?: string|null, license?: string|null,
 *          classifiers?: string[]|null}} meta
 * @returns {string|null} a short license id, or null if none is stated
 */
export function pickPyLicense(meta) {
  const expr = meta?.licenseExpression?.trim();
  if (expr) return expr;

  const fromClassifiers = (meta?.classifiers ?? [])
    .filter((c) => c.startsWith("License ::"))
    .map((c) => c.split("::").map((s) => s.trim()).pop())
    .filter((name) => name && name !== "OSI Approved")
    .map((name) => CLASSIFIER_TO_SPDX[name] ?? name);
  if (fromClassifiers.length > 0) return [...new Set(fromClassifiers)].join(" OR ");

  const legacy = meta?.license?.trim();
  if (legacy && legacy.length <= 40 && !legacy.includes("\n")) return legacy;

  return null;
}
