// Barrel for the Reflex Arena engine core. Exports exactly what the Stage 1
// interface contract declares — consumers (and the oracle spec) import only this.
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
  Layout,
  Outcome,
  PendingAccent,
  RunScore,
  ScoredWord,
} from "./types";
