/**
 * Merges `git log` commit identities into one entry per real person, used
 * by `generate-contributors.mjs`.
 *
 * Two commits belong to the same person if they share ANY of these keys,
 * transitively (so A~B by email and B~C by name puts A, B, C together):
 *
 *   - email:  the lower-cased author email. Catches one person under two
 *             names (`Raj Kumar` / `Rajkumar Arumugam`, same address).
 *   - name:   the author name, case-folded with accents, spaces and
 *             punctuation stripped. Catches one person under two emails
 *             (a personal address locally, GitHub's noreply address for
 *             web-UI commits) who kept the same display name.
 *   - login:  the GitHub username embedded in a noreply address
 *             (`151425867+InndharMuthukumaran@users.noreply.github.com`),
 *             normalized the same way as a name and matched against the
 *             same keyspace. Catches the case where BOTH the name and the
 *             email differ (`Inndhar M` via the web UI vs
 *             `InndharMuthukumaran` locally) — neither email nor name
 *             alone links those two.
 *
 * Implemented as union-find (disjoint sets): each distinct identity
 * (email + name pair) is a node; each key links every node that has it.
 * Near-linear in the number of distinct identities, and order-independent,
 * unlike a single-pass "look up by email, else by name" map, which misses
 * chains whose linking commit appears late in the log.
 *
 * Known trade-off of name-keying: two different people with the exact same
 * normalized name (two commits as just "alex") would be merged. `.mailmap`
 * at the repo root (read via `%aN`/`%aE`) remains the override for that.
 *
 * No git calls, no fs, no network — pure function, unit-testable.
 */

const NOREPLY_RE = /^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$/i;

/** Case-fold, strip accents, drop everything that isn't a letter or digit. */
export function normalizeName(name) {
  return (name ?? "")
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]/gu, "");
}

/** The GitHub login in a noreply address, or null for any other address. */
export function noreplyLogin(email) {
  const m = (email ?? "").trim().match(NOREPLY_RE);
  return m ? m[1] : null;
}

function identityKeys(name, email) {
  const keys = [];
  const e = (email ?? "").trim().toLowerCase();
  if (e) keys.push(`email:${e}`);
  const n = normalizeName(name);
  if (n) keys.push(`name:${n}`);
  const login = normalizeName(noreplyLogin(email));
  // Same `name:` keyspace on purpose: a login IS a name for matching.
  if (login) keys.push(`name:${login}`);
  return keys;
}

/**
 * @param {{name: string, email: string, date: string}[]} commits
 *   newest-first, as `git log` emits them
 * @returns {{name: string, email: string, commits: number,
 *            firstCommit: string, lastCommit: string}[]}
 *   one entry per merged person, most commits first
 */
export function mergeContributors(commits) {
  const parent = [];
  const find = (i) => {
    while (parent[i] !== i) {
      parent[i] = parent[parent[i]]; // path halving
      i = parent[i];
    }
    return i;
  };
  const union = (a, b) => {
    const ra = find(a);
    const rb = find(b);
    if (ra !== rb) parent[rb] = ra;
  };

  const nodeOf = new Map(); // commit index -> node id
  const keyOwner = new Map(); // identity key -> first node id seen with it
  const identityNode = new Map(); // "email\x1fname" -> node id

  commits.forEach((c, idx) => {
    const id = `${(c.email ?? "").toLowerCase()}\x1f${c.name ?? ""}`;
    let node = identityNode.get(id);
    if (node === undefined) {
      node = parent.length;
      parent.push(node);
      identityNode.set(id, node);
      for (const key of identityKeys(c.name, c.email)) {
        const owner = keyOwner.get(key);
        if (owner === undefined) keyOwner.set(key, node);
        else union(owner, node);
      }
    }
    nodeOf.set(idx, node);
  });

  const groups = new Map(); // root -> aggregate
  commits.forEach((c, idx) => {
    const root = find(nodeOf.get(idx));
    let g = groups.get(root);
    if (!g) {
      // First commit seen for a group is its newest: its name is the
      // display name, so a rename takes effect going forward.
      g = { name: c.name, email: null, commits: 0, firstCommit: c.date, lastCommit: c.date };
      groups.set(root, g);
    }
    g.commits += 1;
    // Prefer the newest real (non-noreply) address for display.
    if (!g.email && c.email && !noreplyLogin(c.email)) g.email = c.email;
    if (c.date < g.firstCommit) g.firstCommit = c.date;
    if (c.date > g.lastCommit) g.lastCommit = c.date;
  });

  // A person who only ever committed via the web UI keeps the noreply address.
  for (const [root, g] of groups) {
    if (!g.email) {
      const c = commits.find((_, idx) => find(nodeOf.get(idx)) === root);
      g.email = c?.email ?? "";
    }
  }

  return [...groups.values()].sort(
    (a, b) => b.commits - a.commits || a.name.localeCompare(b.name),
  );
}
