/**
 * zod schemas for every identity form. Each mirrors the shape of the
 * backend's own Pydantic schema (`app/modules/identity/schemas.py`) —
 * write the rule once, reuse it for the field error message and the
 * disabled state on submit.
 *
 * Password strength is NOT re-implemented here: `registration.md` §4
 * commits to a server-side `zxcvbn` score check (Stage 3, "queued"), not
 * a client-side rule set — a rule-based client check would accept
 * `Passw0rd!` and reject a long, genuinely strong passphrase, exactly
 * what that doc rejects. The client only enforces a sane minimum length
 * so the request isn't sent empty; the real verdict is the server's.
 */
import { z } from "zod";

export const emailField = z.string().trim().min(1, "Enter your email").email("Enter a valid email");

export const loginSchema = z.object({
  email: emailField,
  password: z.string().min(1, "Enter your password"),
});
export type LoginInput = z.infer<typeof loginSchema>;

export const registerSchema = z
  .object({
    email: emailField,
    password: z.string().min(8, "Use at least 8 characters"),
    confirmPassword: z.string().min(1, "Confirm your password"),
  })
  .refine((value) => value.password === value.confirmPassword, {
    message: "Passwords don't match",
    path: ["confirmPassword"],
  });
export type RegisterInput = z.infer<typeof registerSchema>;

export const forgotPasswordSchema = z.object({
  email: emailField,
});
export type ForgotPasswordInput = z.infer<typeof forgotPasswordSchema>;

export const resetPasswordSchema = z
  .object({
    password: z.string().min(8, "Use at least 8 characters"),
    confirmPassword: z.string().min(1, "Confirm your password"),
  })
  .refine((value) => value.password === value.confirmPassword, {
    message: "Passwords don't match",
    path: ["confirmPassword"],
  });
export type ResetPasswordInput = z.infer<typeof resetPasswordSchema>;

/** Field-by-field error map a form template can read directly. */
export function flattenIssues(error: z.ZodError): Record<string, string> {
  const fieldErrors: Record<string, string> = {};
  for (const issue of error.issues) {
    const key = issue.path[0];
    if (typeof key === "string" && !(key in fieldErrors)) {
      fieldErrors[key] = issue.message;
    }
  }
  return fieldErrors;
}
