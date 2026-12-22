// Public engine and presentation helpers for application consumers.
// Internal engine files use relative imports. Focused tests may import units directly.
export { performanceClock, type Clock } from "./clock";
export { ARENA_CONFIG, type ArenaConfig } from "./config";
export { createDrill, specialKeyGuide, type KeyStep } from "./drill";
export { isConsumedKey, toKeyInput } from "./keyboard-event";
export {
  DEFAULT_KEYBOARD_MODE, KEYBOARD_MODES, parseKeyboardMode, type KeyboardMode,
} from "./keyboard-mode";
export { keycapSymbols } from "./legend";
export { summarizeRun, type RunSummary } from "./results";
export type { Rng } from "./shuffle";
export { createSprint, type FinishedRun, type SprintSnapshot } from "./sprint";
export { effortUnits } from "./effort";
export { esWords } from "./fixtures/es-words";
export { isCorrect, normalizeAnswer } from "./grading";
export { createInputEngine } from "./input-engine";
export { spanishLayout } from "./layouts/es";
export { scoreRun } from "./scoring";
export type {
  ArenaWord,
  InputEngine,
  KeyInput,
  KeyLegend,
  Layout,
  Outcome,
  PendingAccent,
  RunScore,
  ScoredWord,
} from "./types";
