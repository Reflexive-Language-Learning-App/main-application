import { ApiError } from "@/lib/api/client";

// Drafts stay in this tab. Never persist credentials, card answers or the queue.
let owner = "";
const prefix = "reflexive.practice.";
export function setLearner(email: string | null, expiring = false) {
  owner = email?.trim().toLowerCase() ?? "";
  if (expiring && !owner) return;
  try {
    if (!owner || sessionStorage.getItem(prefix + "owner") !== owner) {
      for (const k of Object.keys(sessionStorage)) if (k.startsWith(prefix)) sessionStorage.removeItem(k);
    }
    if (owner) sessionStorage.setItem(prefix + "owner", owner);
  } catch { /* storage disabled */ }
}
export function draft(key: string, value?: string) {
  if (!owner) return "";
  try {
    if (value === "") sessionStorage.removeItem(prefix + key);
    else if (value !== undefined) sessionStorage.setItem(prefix + key, value);
    return sessionStorage.getItem(prefix + key) ?? "";
  } catch { return ""; }
}
export function languagePreference(language?: string) {
  try {
    const key = "immersion.language";
    if (language) localStorage.setItem(key, language);
    return localStorage.getItem(key) || undefined;
  } catch { return language; }
}
export function progressChanged() {
  try { localStorage.setItem("immersion.changed", String(Date.now())); } catch { /* optional */ }
}

export function failureMessage(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 403) return "Check your email verification and account access.";
    if (error.status === 401) return "Your session expired. Log in again.";
    if (error.status === 409 || error.status === 404) return "This activity changed. Reload your saved progress.";
    if (error.status === 422) return "The answer could not be accepted. Check the input and try again.";
    if (error.status >= 500) return "The learning service is unavailable. Try again shortly.";
  }
  return "Couldn’t reach the server. Check your connection and try again.";
}
