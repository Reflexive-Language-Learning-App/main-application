/**
 * Shared "is this author actually a contributor, or tooling committing on
 * someone's behalf" check, used by `generate-contributors.mjs`.
 *
 * Kept in sync with the `excludeUsers` value in
 * `.github/workflows/update-contributors.yml` — both lists exist for the
 * same reason that workflow states: a CI bot, GitHub's own web-UI commit
 * identity, Dependabot, or an AI assistant committing under someone's
 * name isn't a "dev" in the sense the About page means.
 *
 * No git calls, no fs, no network — pure string check — so it's
 * unit-testable on its own, without re-running generate-contributors.mjs's
 * `git log` invocation.
 */

// Keep this list in sync with the `excludeUsers` value in
// .github/workflows/update-contributors.yml ("github-actions web-flow
// dependabot claude").
const EXCLUDED_LOGINS = ["github-actions", "web-flow", "dependabot", "claude"];

/**
 * @param {string} name  `git log`'s `%aN` (mailmap-resolved author name)
 * @param {string} email `git log`'s `%aE` (mailmap-resolved author email)
 * @returns {boolean} true if this commit's author should be excluded
 */
export function isExcludedAuthor(name, email) {
  if (!name && !email) return false;
  const haystack = `${name ?? ""} ${email ?? ""}`.toLowerCase();

  // `git log` already renders a bot's name with a literal "[bot]" suffix
  // (e.g. "github-actions[bot]") — catch that regardless of which of the
  // named logins below it does or doesn't also match.
  if (haystack.includes("[bot]")) return true;

  return EXCLUDED_LOGINS.some((login) => haystack.includes(login));
}
