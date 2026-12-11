#!/usr/bin/env node
/**
 * Generates `public/contributors.json` — "devs info lifted from git log"
 * for the About page, instead of a hand-typed list that silently drifts
 * from who has actually committed.
 *
 * Merges commits into one entry per person by email, by normalized
 * display name, AND by the GitHub login inside a noreply address — any
 * one shared key is enough, transitively. Email alone misses the same
 * person committing locally and via GitHub's web UI; name alone misses a
 * rename. See `lib/contributor-identity.mjs` for the rules and the one
 * known trade-off (identical names merge). The display name shown is the
 * one on that person's most recent commit, so a rename takes effect
 * going forward without editing this script.
 *
 * `%aE`/`%aN` (mailmap-aware), not `%ae`/`%an` (raw): `.mailmap` at the
 * repo root stays the manual override for anything the automatic rules
 * get wrong.
 *
 * Bot authors (`github-actions[bot]`, matched by the literal `[bot]`
 * suffix `git log` already gives those commits) are excluded — a CI bot
 * isn't a "dev" in the sense this page means. Same reasoning excludes
 * any identity `lib/contributor-filter.mjs`'s `isExcludedAuthor` covers
 * — kept in sync with `update-contributors.yml`'s own `excludeUsers`
 * list for the same reason that workflow states one: tooling that
 * commits on someone's behalf (including an AI assistant) isn't a
 * contributor either. Split into its own file, with no side effects of
 * its own, so it's unit-testable without re-running this script's git
 * call.
 *
 * Run via `npm run contributors` (see package.json); wired into `build`
 * alongside `generate-licenses.mjs` for the same reason — see that
 * file's header.
 */
import { execFileSync } from "node:child_process";
import { writeFileSync, mkdirSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

import { isExcludedAuthor } from "./lib/contributor-filter.mjs";
import { mergeContributors } from "./lib/contributor-identity.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "..", "..", ".."); // scripts -> Frontend -> Source-code -> repo root

const raw = execFileSync(
  "git",
  ["log", "--format=%aE%x1f%aN%x1f%ad", "--date=short"],
  { cwd: repoRoot, encoding: "utf-8" },
);

const commits = [];
for (const line of raw.trim().split("\n")) {
  if (!line) continue;
  const [email, name, date] = line.split("\x1f");
  if (isExcludedAuthor(name, email)) continue;
  commits.push({ email, name, date });
}

const contributors = mergeContributors(commits);

const manifest = { generatedAt: new Date().toISOString(), contributors };

const outDir = resolve(here, "..", "public");
mkdirSync(outDir, { recursive: true });
writeFileSync(resolve(outDir, "contributors.json"), JSON.stringify(manifest, null, 2) + "\n");
console.log(`Wrote ${contributors.length} contributor(s).`);
