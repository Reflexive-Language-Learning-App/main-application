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
 * Bot authors (`github-actions[bot]`, matched by the literal `[bot]`
 * suffix `git log` already gives those commits) are excluded — a CI bot
 * isn't a "dev" in the sense this page means.
 *
 * Run via `npm run contributors` (see package.json); wired into `build`
 * alongside `generate-licenses.mjs` for the same reason — see that
 * file's header.
 */
import { execFileSync } from "node:child_process";
import { writeFileSync, mkdirSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "..", "..", ".."); // scripts -> Frontend -> Source-code -> repo root

const raw = execFileSync(
  "git",
  ["log", "--format=%ae%x1f%an%x1f%ad", "--date=short"],
  { cwd: repoRoot, encoding: "utf-8" },
);

const byEmail = new Map();
for (const line of raw.trim().split("\n")) {
  if (!line) continue;
  const [email, name, date] = line.split("\x1f");
  if (name.includes("[bot]") || email.includes("[bot]")) continue;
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
