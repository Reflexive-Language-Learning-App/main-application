#!/usr/bin/env node
/**
 * Generates `public/contributors.json` — "devs info lifted from git log"
 * for the About page, instead of a hand-typed list that silently drifts
 * from who has actually committed.
 *
 * Groups commits by email (the stable identity `git` itself uses for
 * `shortlog -e`), because the same person has committed here under two
 * different `user.name` values (`Raj Kumar` / `Rajkumar Arumugam`) — the
 * email is what's actually the same both times. The *display* name shown
 * is whichever `user.name` made that email's most recent commit, so a
 * rename takes effect going forward without editing this script.
 *
 * `%aE`/`%aN` (mailmap-aware), not `%ae`/`%an` (raw): the reverse of the
 * above also happens — the *same* person committing under two different
 * *emails* (a personal address locally, GitHub's own noreply address for
 * web-UI commits) — and grouping by raw email can't catch that; it's
 * what `git`'s own `.mailmap` (repo root) exists to fix, so read through
 * it rather than re-solving identity merging by hand here.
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

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "..", "..", ".."); // scripts -> Frontend -> Source-code -> repo root

const raw = execFileSync(
  "git",
  ["log", "--format=%aE%x1f%aN%x1f%ad", "--date=short"],
  { cwd: repoRoot, encoding: "utf-8" },
);

const byEmail = new Map();
for (const line of raw.trim().split("\n")) {
  if (!line) continue;
  const [email, name, date] = line.split("\x1f");
  if (isExcludedAuthor(name, email)) continue;
  const entry = byEmail.get(email) ?? { email, name, commits: 0, firstDate: date, lastDate: date };
  entry.commits += 1;
  // `git log` is newest-first, so the *first* line seen for an email is
  // its most recent commit/name, and the *last* line seen is its oldest.
  entry.lastDate = date;
  byEmail.set(email, entry);
}

const contributors = [...byEmail.values()]
  .sort((a, b) => b.commits - a.commits)
  .map(({ email, name, commits, firstDate, lastDate }) => ({
    name,
    email,
    commits,
    firstCommit: lastDate,
    lastCommit: firstDate,
  }));

const manifest = { generatedAt: new Date().toISOString(), contributors };

const outDir = resolve(here, "..", "public");
mkdirSync(outDir, { recursive: true });
writeFileSync(resolve(outDir, "contributors.json"), JSON.stringify(manifest, null, 2) + "\n");
console.log(`Wrote ${contributors.length} contributor(s).`);
