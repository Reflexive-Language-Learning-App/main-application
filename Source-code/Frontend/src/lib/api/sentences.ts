import { apiRequest } from "./client";

export type Preferences = { quiet: boolean; unrestricted: boolean; experimental?: boolean };
export type Mode = "jumbler" | "cloze";
export type Note = { key: string; term: string; meaning: string; due: boolean; topic: string; completed: number; total: number };
export type Practice = {
  eligible: number;
  due: number;
  available: number;
  preferences: Preferences;
  attempt: null | {
    credits?: { id: number; author: string }[];
    mode: Mode;
    token: string;
    translation: string;
    infinitive: string;
    chunks: string[];
    prompt: string;
    popup: boolean;
    notes: Note[];
    result: null | { correct: boolean; solution: string };
  };
};
export type Action = "open" | "start" | "continue" | "grade" | "next" | "exit";

export async function readPreferences(language: string): Promise<Preferences> {
  const path = "/api/immersion/sentences/" + encodeURIComponent(language) + "/preferences";
  return (await apiRequest(path, { cache: "no-store" })).json();
}

export async function sentenceRequest({ language = "es", ...body }: {
  language?: string;
  topic?: string;
  action: Action | "save" | "import";
  preferences?: Preferences;
  mode?: Mode;
  token?: string;
  answer?: string;
}) {
  return (await apiRequest("/api/immersion/sentences/" + encodeURIComponent(language), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })).json();
}

const key = "immersion.guest.es.sentences";
export function guestPreferences(value?: Preferences): Preferences | undefined {
  try {
    if (value) localStorage.setItem(key, JSON.stringify(value));
    const saved = JSON.parse(localStorage.getItem(key) ?? "null");
    if (saved) return { quiet: saved.quiet === true, unrestricted: saved.unrestricted === true, ...(saved.experimental === true ? { experimental: true } : {}) };
  } catch { /* Optional browser storage. */ }
}

let pending: Promise<void> | undefined;
export function syncGuest() {
  const preferences = guestPreferences();
  if (!preferences) return;
  return pending ??= sentenceRequest({ action: "import", preferences })
    .then(() => { localStorage.removeItem(key); })
    .finally(() => { pending = undefined; });
}
