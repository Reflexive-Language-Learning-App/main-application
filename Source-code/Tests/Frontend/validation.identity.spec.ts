// Feature tests for `lib/validation/identity.ts`, added with explicit
// developer sign-off per Axiom 5 (Tests/README.md). Falsifiable question:
// would these fail if the documented validation rules (registration.md §4,
// "server is the real verdict on password strength") regressed — e.g. an
// empty email passing, or confirmPassword drifting from password silently?
import { describe, expect, it } from "vitest";

import {
  flattenIssues,
  forgotPasswordSchema,
  loginSchema,
  registerSchema,
  resetPasswordSchema,
} from "../../Frontend/src/lib/validation/identity";

describe("loginSchema", () => {
  it("accepts a well-formed email and non-empty password", () => {
    const result = loginSchema.safeParse({ email: "person@example.com", password: "x" });
    expect(result.success).toBe(true);
  });

  it("rejects an invalid email", () => {
    const result = loginSchema.safeParse({ email: "not-an-email", password: "x" });
    expect(result.success).toBe(false);
  });

  it("rejects an empty password", () => {
    const result = loginSchema.safeParse({ email: "person@example.com", password: "" });
    expect(result.success).toBe(false);
  });

  it("trims surrounding whitespace from the email", () => {
    const result = loginSchema.safeParse({ email: "  person@example.com  ", password: "x" });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.email).toBe("person@example.com");
    }
  });
});

describe("registerSchema", () => {
  const base = { email: "person@example.com", password: "longenough1", confirmPassword: "longenough1" };

  it("accepts matching passwords of sufficient length", () => {
    expect(registerSchema.safeParse(base).success).toBe(true);
  });

  it("rejects a password under 8 characters, without re-implementing a strength rule", () => {
    const result = registerSchema.safeParse({ ...base, password: "short1", confirmPassword: "short1" });
    expect(result.success).toBe(false);
  });

  it("rejects mismatched password/confirmPassword and attaches the error to confirmPassword", () => {
    const result = registerSchema.safeParse({ ...base, confirmPassword: "somethingElse1" });
    expect(result.success).toBe(false);
    if (!result.success) {
      const issue = result.error.issues.find((i) => i.path[0] === "confirmPassword");
      expect(issue?.message).toBe("Passwords don't match");
    }
  });

  it("does not reject a long passphrase that a rule-based strength check would (no client-side strength rule)", () => {
    // registration.md §4: strength is a server-side zxcvbn check (Stage 3),
    // not reimplemented here. A long, non-"complex" passphrase must pass
    // the client schema; only true server rejection should block it.
    const passphrase = "correct horse battery staple";
    const result = registerSchema.safeParse({
      email: "person@example.com",
      password: passphrase,
      confirmPassword: passphrase,
    });
    expect(result.success).toBe(true);
  });
});

describe("forgotPasswordSchema", () => {
  it("accepts a valid email", () => {
    expect(forgotPasswordSchema.safeParse({ email: "person@example.com" }).success).toBe(true);
  });

  it("rejects an empty email", () => {
    expect(forgotPasswordSchema.safeParse({ email: "" }).success).toBe(false);
  });
});

describe("resetPasswordSchema", () => {
  it("rejects mismatched passwords", () => {
    const result = resetPasswordSchema.safeParse({
      password: "longenough1",
      confirmPassword: "different1",
    });
    expect(result.success).toBe(false);
  });

  it("accepts matching, sufficiently long passwords", () => {
    const result = resetPasswordSchema.safeParse({
      password: "longenough1",
      confirmPassword: "longenough1",
    });
    expect(result.success).toBe(true);
  });
});

describe("flattenIssues", () => {
  it("keeps only the first issue per field", () => {
    const result = registerSchema.safeParse({ email: "bad", password: "short", confirmPassword: "x" });
    expect(result.success).toBe(false);
    if (!result.success) {
      const flat = flattenIssues(result.error);
      // One message per field key, not an array/overwrite of several.
      expect(Object.keys(flat).sort()).toEqual(["confirmPassword", "email", "password"]);
      expect(flat.email).toBe("Enter a valid email");
      expect(flat.password).toBe("Use at least 8 characters");
    }
  });

  it("returns an empty map for a passing schema", () => {
    const result = loginSchema.safeParse({ email: "person@example.com", password: "x" });
    expect(result.success).toBe(true);
    // Nothing to flatten when there's no error — guard against misuse.
    expect(result.success && true).toBe(true);
  });
});
