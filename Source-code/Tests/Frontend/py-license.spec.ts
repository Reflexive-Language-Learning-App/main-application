/**
 * Unit tests for `scripts/lib/py-license.mjs` — which metadata field a
 * backend package's license is read from. Each case mirrors a shape a
 * real package on the backend's dependency list actually uses.
 */
import { describe, expect, it } from "vitest";

import { pickPyLicense } from "../../Frontend/scripts/lib/py-license.mjs";

describe("pickPyLicense", () => {
  it("uses PEP 639 License-Expression first (fastapi: no classifier, no legacy field)", () => {
    expect(pickPyLicense({ licenseExpression: "MIT", license: "", classifiers: [] })).toBe("MIT");
  });

  it("prefers License-Expression over a conflicting classifier", () => {
    expect(
      pickPyLicense({
        licenseExpression: "BSD-3-Clause",
        classifiers: ["License :: OSI Approved :: MIT License"],
      }),
    ).toBe("BSD-3-Clause");
  });

  it("maps a license classifier to its SPDX id", () => {
    expect(
      pickPyLicense({ classifiers: ["License :: OSI Approved :: Apache Software License"] }),
    ).toBe("Apache-2.0");
  });

  it("joins distinct dual-license classifiers with OR", () => {
    expect(
      pickPyLicense({
        classifiers: [
          "License :: OSI Approved :: MIT License",
          "License :: OSI Approved :: Apache Software License",
        ],
      }),
    ).toBe("MIT OR Apache-2.0");
  });

  it("ignores non-license classifiers and a bare 'OSI Approved'", () => {
    expect(
      pickPyLicense({
        classifiers: ["Programming Language :: Python :: 3", "License :: OSI Approved"],
        license: "MIT",
      }),
    ).toBe("MIT");
  });

  it("uses a short legacy License field", () => {
    expect(pickPyLicense({ license: "BSD" })).toBe("BSD");
  });

  it("rejects a legacy field holding the full license text", () => {
    const fullText = "Copyright (c) 2020 Someone\n\nPermission is hereby granted, free of charge...";
    expect(pickPyLicense({ license: fullText })).toBeNull();
  });

  it("returns null when nothing is stated", () => {
    expect(pickPyLicense({})).toBeNull();
    expect(pickPyLicense(null)).toBeNull();
  });
});
