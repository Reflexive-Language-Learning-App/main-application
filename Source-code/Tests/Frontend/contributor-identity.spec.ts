/**
 * Unit tests for `scripts/lib/contributor-identity.mjs` — the rules that
 * decide which `git log` identities are the same person on the About page.
 * Each case below is a way the merge has actually needed to work (or
 * would silently regress) in this repo's own history.
 */
import { describe, expect, it } from "vitest";

import {
  mergeContributors,
  noreplyLogin,
  normalizeName,
} from "../../Frontend/scripts/lib/contributor-identity.mjs";

const c = (name: string, email: string, date: string) => ({ name, email, date });

describe("normalizeName", () => {
  it("folds case, accents, spaces and punctuation", () => {
    expect(normalizeName("José P")).toBe("josep");
    expect(normalizeName("jose-p")).toBe("josep");
    expect(normalizeName("Raj Kumar")).toBe("rajkumar");
  });

  it("keeps non-Latin letters instead of stripping them to nothing", () => {
    expect(normalizeName("ராஜ் குமார்")).not.toBe("");
  });

  it("returns an empty string for a missing name", () => {
    expect(normalizeName(undefined)).toBe("");
  });
});

describe("noreplyLogin", () => {
  it("extracts the login from both noreply address formats", () => {
    expect(noreplyLogin("151425867+InndharMuthukumaran@users.noreply.github.com")).toBe(
      "InndharMuthukumaran",
    );
    expect(noreplyLogin("someone@users.noreply.github.com")).toBe("someone");
  });

  it("returns null for an ordinary address", () => {
    expect(noreplyLogin("rajkumart5897@gmail.com")).toBeNull();
  });
});

describe("mergeContributors", () => {
  it("merges one email used under two names", () => {
    const out = mergeContributors([
      c("Raj Kumar", "raj@example.com", "2026-12-11"),
      c("Rajkumar Arumugam", "raj@example.com", "2026-12-01"),
    ]);
    expect(out).toHaveLength(1);
    expect(out[0]).toMatchObject({ name: "Raj Kumar", commits: 2 });
  });

  it("merges one name used under two emails", () => {
    const out = mergeContributors([
      c("Raj Kumar", "raj@work.example", "2026-12-11"),
      c("raj kumar", "raj@home.example", "2026-12-01"),
    ]);
    expect(out).toHaveLength(1);
    expect(out[0].commits).toBe(2);
  });

  it("merges via the GitHub login in a noreply address when name AND email differ", () => {
    // The real case on this repo's other branches: web-UI commits as
    // "Inndhar M" (noreply) vs local commits as "InndharMuthukumaran".
    const out = mergeContributors([
      c("Inndhar M", "151425867+InndharMuthukumaran@users.noreply.github.com", "2026-12-09"),
      c("InndharMuthukumaran", "inndhar18@gmail.com", "2026-12-01"),
    ]);
    expect(out).toHaveLength(1);
    expect(out[0].commits).toBe(2);
  });

  it("links a chain transitively, whatever order the linking commit appears in", () => {
    // A~B only by email, B~C only by name; the B commit comes last.
    const out = mergeContributors([
      c("Alpha", "a@x.example", "2026-12-03"),
      c("Beta", "c@z.example", "2026-12-02"),
      c("Beta", "a@x.example", "2026-12-01"),
    ]);
    expect(out).toHaveLength(1);
    expect(out[0].commits).toBe(3);
  });

  it("keeps people with nothing in common apart", () => {
    const out = mergeContributors([
      c("Alpha", "a@x.example", "2026-12-02"),
      c("Beta", "b@y.example", "2026-12-01"),
    ]);
    expect(out).toHaveLength(2);
  });

  it("shows the newest commit's name and the newest non-noreply email", () => {
    const out = mergeContributors([
      c("New Name", "1+login@users.noreply.github.com", "2026-12-10"),
      c("login", "real@example.com", "2026-12-05"),
    ]);
    expect(out[0].name).toBe("New Name");
    expect(out[0].email).toBe("real@example.com");
  });

  it("falls back to the noreply address for a web-UI-only contributor", () => {
    const out = mergeContributors([c("Web Only", "9+webonly@users.noreply.github.com", "2026-12-01")]);
    expect(out[0].email).toBe("9+webonly@users.noreply.github.com");
  });

  it("reports the oldest and newest dates and sorts by commit count", () => {
    const out = mergeContributors([
      c("Few", "few@example.com", "2026-12-09"),
      c("Many", "many@example.com", "2026-12-08"),
      c("Many", "many@example.com", "2026-12-02"),
      c("Many", "many@example.com", "2026-12-05"),
    ]);
    expect(out.map((p) => p.name)).toEqual(["Many", "Few"]);
    expect(out[0]).toMatchObject({ firstCommit: "2026-12-02", lastCommit: "2026-12-08" });
  });
});
