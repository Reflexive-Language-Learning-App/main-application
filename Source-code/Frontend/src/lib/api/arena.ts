import { apiRequest, ApiError } from "./client";
import type { ArenaWord, FinishedRun, RunSummary } from "../arena";

export async function account(signal: AbortSignal): Promise<string> {
  const response = await apiRequest("/api/identity/users/me", {
    signal: AbortSignal.any([signal, AbortSignal.timeout(8000)]),
  });
  return (await response.json()).id;
}
export interface Batch {
  session_id: string;
  batch_index: number;
  words: (Omit<ArenaWord, "id"> & { word_id: string })[];
}
export function decode(batch: Batch): ArenaWord[] {
  return batch.words.map(({ word_id, ...word }) => ({ id: word_id, ...word }));
}
export interface Begin { begin_at: string; server_now: string }
export interface Result {
  net_score: number; solved_units: number; deleted_units: number; accuracy: number;
  skips: number; words_solved: number; mismatches: number; units_per_sec: number;
}

export function transient(error: unknown) {
  return error instanceof ApiError
    ? error.status >= 500 || [408, 429].includes(error.status) || error.code === "SUBMIT_EARLY"
    : error instanceof TypeError || (error instanceof DOMException && error.name === "TimeoutError");
}

/** Clear backoff timers immediately on quit, replacement or unmount. */
export function waitForRetry(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    signal.throwIfAborted();
    const timer = setTimeout(() => {
      signal.removeEventListener("abort", cancel);
      resolve();
    }, ms);
    function cancel() {
      clearTimeout(timer);
      reject(signal.reason);
    }
    signal.addEventListener("abort", cancel, { once: true });
  });
}

export async function retry<T>(request: () => Promise<T>, signal: AbortSignal, progress?: (n: number) => void): Promise<T> {
  for (let n = 0; ; n++) {
    signal.throwIfAborted();
    progress?.(n + 1);
    try {
      return await request();
    } catch (error) {
      if (n >= 4 || !transient(error)) throw error;
      await waitForRetry(1000 * 2 ** n, signal);
    }
  }
}
export async function post<T>(path: string, body: unknown, signal: AbortSignal): Promise<T> {
  const response = await apiRequest("/api/reflex-arena/sprints/" + path, {
    method: "POST", body: JSON.stringify(body),
    signal: AbortSignal.any([signal, AbortSignal.timeout(8000)]),
  });
  return response.json();
}

export function payload(run: FinishedRun) {
  return {
    input_method: "physical_mapped",
    words: run.words.filter(w => w.outcome !== "unfinished").map(w => ({
      word_id: w.wordId, typed_answer: w.typedAnswer, deleted_units: w.deletedUnits,
      reaction_ms: w.reactionMs, is_skipped: w.outcome === "skipped",
    })),
  };
}

export interface Pending {
  owner: string; session: string; expires: number; ranked: boolean;
  body: ReturnType<typeof payload>; local: RunSummary;
}
const prefix = "arena:pending:v1:";
export function remember(p: Pending) {
  try { localStorage.setItem(prefix + p.owner, JSON.stringify(p)); } catch { /* memory only */ }
}
export function forget(p: Pending) {
  try {
    const key = prefix + p.owner;
    if (JSON.parse(localStorage.getItem(key) ?? "null")?.session === p.session) localStorage.removeItem(key);
  } catch { /* storage disabled */ }
}
export function recover(owner: string): Pending | null {
  try {
    const key = prefix + owner;
    const p: Pending | null = JSON.parse(localStorage.getItem(key) ?? "null");
    if (p?.owner === owner && p.expires > Date.now() && /^[a-f0-9-]{36}$/.test(p.session)
      && Array.isArray(p.body?.words) && Array.isArray(p.local?.skippedReview)) return p;
    localStorage.removeItem(key);
  } catch { /* storage disabled or invalid */ }
  return null;
}
