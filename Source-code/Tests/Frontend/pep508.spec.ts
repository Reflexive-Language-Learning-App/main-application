/**
 * Unit tests for `scripts/lib/pep508.mjs`. `extractDependencyArray`'s
 * apostrophe-in-comment case is a regression test for a real bug: an
 * apostrophe inside a full-line comment in `Backend/pyproject.toml`
 * (".../identity/email.py's module docstring for why a blocking call
 * isn't acceptable...") was read as a string delimiter, leaking the
 * comment text between the two apostrophes in as a fake dependency
 * spec (name "s", a chunk of the comment as its "version").
 */
import { describe, expect, it } from "vitest";

import { extractDependencyArray, parsePep508 } from "../../Frontend/scripts/lib/pep508.mjs";

describe("extractDependencyArray", () => {
  it("extracts double-quoted specs and skips a whole-line comment", () => {
    const toml = `
dependencies = [
    "fastapi>=0.115",
    # a comment line, ignored
    "uvicorn[standard]>=0.30",
]
`;
    expect(extractDependencyArray(toml, "dependencies")).toEqual([
      "fastapi>=0.115",
      "uvicorn[standard]>=0.30",
    ]);
  });

  it("does not leak a comment's apostrophe in as a fake spec (regression)", () => {
    const toml = `
dependencies = [
    "fastapi-users[sqlalchemy]>=15.0",
    # identity/email.py's module docstring for why a blocking call isn't
    # acceptable inside an awaited fastapi-users hook.
    "aiosmtplib>=3.0",
]
`;
    expect(extractDependencyArray(toml, "dependencies")).toEqual([
      "fastapi-users[sqlalchemy]>=15.0",
      "aiosmtplib>=3.0",
    ]);
  });

  it("still reads a real single-quoted spec on its own line", () => {
    const toml = `
dependencies = [
    'fastapi>=0.115',
]
`;
    expect(extractDependencyArray(toml, "dependencies")).toEqual(["fastapi>=0.115"]);
  });

  it("returns an empty array when the key is absent", () => {
    expect(extractDependencyArray("dependencies = []", "dev")).toEqual([]);
  });

  it("only reads the named key, not a same-named substring elsewhere", () => {
    const toml = `
dependencies = [
    "fastapi>=0.115",
]
dev = [
    "pytest>=8.2",
]
`;
    expect(extractDependencyArray(toml, "dev")).toEqual(["pytest>=8.2"]);
  });
});

describe("parsePep508", () => {
  it("splits name and version specifier", () => {
    expect(parsePep508("fastapi>=0.115")).toEqual({ name: "fastapi", requested: ">=0.115" });
  });

  it("drops a bracketed extras list", () => {
    expect(parsePep508("uvicorn[standard]>=0.30")).toEqual({ name: "uvicorn", requested: ">=0.30" });
    expect(parsePep508("fastapi-users[sqlalchemy]>=15.0")).toEqual({
      name: "fastapi-users",
      requested: ">=15.0",
    });
  });

  it("normalizes PEP 503 name separators and case", () => {
    expect(parsePep508("Foo_Bar.Baz>=1.0").name).toBe("foo-bar-baz");
  });

  it("drops an environment marker", () => {
    expect(parsePep508('somepkg; python_version>="3.11"')).toEqual({
      name: "somepkg",
      requested: "",
    });
  });
});
