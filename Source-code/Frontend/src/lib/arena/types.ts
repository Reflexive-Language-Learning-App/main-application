// Reflex Arena — shared types for the engine core (Stage 1). Pure TypeScript:
// nothing in `lib/arena/` may import Vue, touch the DOM, or do network I/O.

/** Languages the engine knows. Stage 1 is Spanish only; more arrive as data. */
export type LanguageCode = "es";

/** A dead key that has been pressed and is waiting for the vowel it modifies. */
export type Accent = "acute" | "diaeresis";
export type PendingAccent = Accent | null;

/** One `keydown`. `code` is KeyboardEvent.code (the physical key). */
export interface KeyInput {
  code: string;
  shift?: boolean;
  repeat?: boolean; // reserved for Stage 2; the engine itself never reads it
}

export interface InputEngine {
  /** Process one key press. Unknown keys are ignored and change nothing. */
  handleKey(key: KeyInput): void;
  /** Typed text so far: NFC, lowercase. */
  readonly buffer: string;
  /** An accent key was pressed and is waiting for a vowel. */
  readonly pendingAccent: PendingAccent;
  /** Deleted units accumulated for the current word since the last reset(). */
  readonly deletedUnits: number;
  /** Start a new word: clears buffer, pending accent and deleted units. */
  reset(): void;
}

/** What one physical key does when it is a dead key (Quote → acute, Shift+Quote → diaeresis). */
export interface DeadKeyDef {
  plain: Accent;
  shifted: Accent;
}

/**
 * One keycap on the on-screen keyboard. Only presentation lives here (which physical
 * key, and the QWERTY label printed on it). What the key PRODUCES is never stored
 * twice — `keycapSymbols()` derives it from `chars` / `deadKeys`, so the keyboard
 * can never teach a different key than the engine actually types.
 */
export interface KeyLegend {
  /** `KeyboardEvent.code` this cap lights up for. */
  code: string;
  /** The QWERTY label printed on the key. */
  label: string;
}

/**
 * A language layout is plain data: which physical key produces what, which keys are
 * dead keys, how accents combine, and the legends for the on-screen keyboard.
 */
export interface Layout {
  language: LanguageCode;
  /** `code` → the lowercase character it types (Shift is ignored). */
  chars: Readonly<Record<string, string>>;
  /** `code` → dead-key behaviour. */
  deadKeys: Readonly<Record<string, DeadKeyDef>>;
  /** accent → base character → composed character. */
  compose: Readonly<Record<Accent, Readonly<Record<string, string>>>>;
  /** How each dead-key accent is drawn on a keycap (´ ¨). */
  accentGlyphs: Readonly<Record<Accent, string>>;
  /** Keyboard rows, top to bottom, for the Stage 2 on-screen keyboard (arrangement only). */
  rows: readonly (readonly KeyLegend[])[];
}

// ── Grading / scoring ────────────────────────────────────────────────────────
export type Outcome = "solved" | "skipped" | "unfinished";

export interface ScoredWord {
  reactionMs?: number;
  wordId: string;
  outcome: Outcome;
  /** Accepted variant or partial input for a skipped server prompt. */
  typedAnswer: string;
  /** Deleted units made while typing this word (logged for every outcome). */
  deletedUnits: number;
  /** Fallback for legacy score inputs without an issued answer set. */
  canonicalEffortUnits: number;
}

export interface RunScore {
  solvedUnits: number; // Σ effortUnits(typedAnswer) over solved words
  deletedUnits: number; // Σ deletedUnits over SOLVED words only
  accuracy: number; // solved / (solved + deleted); 1 when both are 0
  skips: number;
  skipPenalty: number; // Sum of Ranked penalties based on minimum accepted effort.
  wordsSolved: number;
  netScore: number; // max(0, round-half-up(solved × accuracy − skipPenalty))
}

// ── Fixtures ─────────────────────────────────────────────────────────────────
export interface ArenaWord {
  id: string;
  prompt: string;
  pos: string;
  context_hint: string | null;
  answer: string; // canonical
  accepted_answers: string[];
  effort_units: number; // canonical
}
