/**
 * Minimal helpers for reading `pyproject.toml`'s `[project]` metadata,
 * used by `generate-licenses.mjs` to list the backend's declared Python
 * dependencies.
 *
 * Deliberately not a full TOML parser or PEP 508 parser — this project's
 * `pyproject.toml` only ever uses plain `key = [...]` string arrays (no
 * inline tables, no nested arrays) for the keys read here, and its
 * dependency specs only ever use the simple `name[extra]>=version` shape
 * (no `;`-environment-markers in practice, though they're still handled
 * below so an unusual spec degrades gracefully instead of throwing).
 */

/**
 * Extracts a top-level string array value, e.g. the `dependencies` in:
 *
 *   dependencies = [
 *       "fastapi>=0.115",
 *       # a comment line, ignored
 *       "uvicorn[standard]>=0.30",
 *   ]
 *
 * @param {string} toml the raw pyproject.toml text
 * @param {string} key  the array's key, e.g. "dependencies" or "dev"
 * @returns {string[]} the raw spec strings, in file order
 */
export function extractDependencyArray(toml, key) {
  const keyPattern = new RegExp(`(^|\\n)\\s*${key}\\s*=\\s*\\[`, "m");
  const keyMatch = toml.match(keyPattern);
  if (!keyMatch) return [];

  const openBracket = toml.indexOf("[", keyMatch.index);
  let depth = 0;
  let end = -1;
  for (let i = openBracket; i < toml.length; i++) {
    if (toml[i] === "[") depth++;
    else if (toml[i] === "]") {
      depth--;
      if (depth === 0) {
        end = i;
        break;
      }
    }
  }
  if (end === -1) return [];

  const body = toml.slice(openBracket + 1, end);
  // Drop whole comment lines before scanning for quotes. An apostrophe
  // inside a comment (e.g. "...email.py's module docstring for why a
  // blocking call isn't acceptable...") is NOT a string delimiter, but
  // the quote-matching regex below can't tell the difference between
  // that apostrophe and a real `'...'` spec — it would happily match
  // from one stray apostrophe to the next one, across line breaks,
  // and return the comment text in between as a fake dependency spec.
  // This project's own comments are always whole lines (never trailing
  // after code on the same line — see pep508.mjs's own module docstring
  // on what this file does and doesn't try to handle), so dropping any
  // line whose trimmed start is `#` is sufficient and doesn't risk
  // eating a real spec.
  const withoutComments = body
    .split("\n")
    .filter((line) => !line.trim().startsWith("#"))
    .join("\n");
  // Pull out only the quoted strings.
  const matches = withoutComments.match(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g) ?? [];
  return matches.map((m) => m.slice(1, -1));
}

const NAME_RE = /^[A-Za-z0-9][A-Za-z0-9._-]*/;

/**
 * Splits a PEP 508 dependency spec into the bare distribution name
 * (PEP 503 normalized, so it matches what `importlib.metadata` reports
 * regardless of case/`-`/`_`/`.` differences) and the version specifier
 * as written, for display.
 *
 * Examples:
 *   "fastapi>=0.115"             -> { name: "fastapi", requested: ">=0.115" }
 *   "uvicorn[standard]>=0.30"    -> { name: "uvicorn", requested: ">=0.30" }
 *   "fastapi-users[sqlalchemy]>=15.0" -> { name: "fastapi-users", requested: ">=15.0" }
 *   "somepkg; python_version>=\"3.11\"" -> { name: "somepkg", requested: "" }
 *
 * @param {string} spec a single raw PEP 508 spec string
 * @returns {{ name: string, requested: string }}
 */
export function parsePep508(spec) {
  const withoutMarker = spec.split(";")[0].trim();

  const nameMatch = withoutMarker.match(NAME_RE);
  const rawName = nameMatch ? nameMatch[0] : withoutMarker;
  const name = rawName.replace(/[-_.]+/g, "-").toLowerCase();

  const afterName = withoutMarker.slice(rawName.length);
  // Drop a bracketed extras list ("[standard]", "[sqlalchemy]") — it's
  // an install-time option, not part of the distribution's identity.
  const afterExtras = afterName.replace(/^\s*\[[^\]]*\]/, "");
  const requested = afterExtras.trim();

  return { name, requested };
}
