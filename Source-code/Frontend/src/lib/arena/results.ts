import { ARENA_CONFIG, type ArenaConfig } from "./config";
import { scoreRun } from "./scoring";
import type { FinishedRun } from "./sprint";
import type { ArenaWord, Outcome, RunScore, ScoredWord } from "./types";

export interface RunSummary extends RunScore {
  durationS: number;
  /** Seconds of sprint per solved word; `null` when nothing was solved. */
  secPerWord: number | null;
  /** Mean prompt-to-answer time. Absent on older pending runs. */
  avgSolveMs?: number | null;
  /** Skipped words with their full details, in the order they were skipped. */
  skippedReview: ArenaWord[];
  /** Older pending submissions only retained skippedReview. Never sent for grading. */
  review?: { word: ArenaWord; outcome: Outcome; answer: string }[];
}

/**
 * Turns a finished run into what the results screen shows. Scoring itself is the
 * Stage 1 `scoreRun`; this only adds the mode rule (Unranked skips carry no
 * deduction — they are still counted) and the review list.
 */
export function summarizeRun(
  run: FinishedRun,
  allWords: readonly ArenaWord[],
  config: ArenaConfig = ARENA_CONFIG,
): RunSummary {
  const byId = new Map(allWords.map((w) => [w.id, w]));

  // With no skip deduction, a skipped word must not reach the penalty sum. Marking it
  // "unfinished" for the scoring call does exactly that (its deletions were already
  // excluded); the skip itself is still counted separately below.
  const forScoring: ScoredWord[] = config.applySkipPenalty
    ? run.words
    : run.words.map((w) => (w.outcome === "skipped" ? { ...w, outcome: "unfinished" as const } : w));
  const score = scoreRun(forScoring, byId);

  const skipped = run.words.filter((w) => w.outcome === "skipped");
  const solved = run.words.filter(w => w.outcome === "solved");
  const avgSolveMs = solved.length && solved.every(w => w.reactionMs != null)
    ? solved.reduce((total, w) => total + w.reactionMs!, 0) / solved.length
    : null;
  const durationS = run.durationMs / 1000;

  return {
    ...score,
    skips: skipped.length,
    skipPenalty: config.applySkipPenalty ? score.skipPenalty : 0,
    durationS,
    avgSolveMs,
    secPerWord: score.wordsSolved > 0 ? durationS / score.wordsSolved : null,
    review: run.words.flatMap(({ wordId, outcome, typedAnswer }) => {
      const word = byId.get(wordId);
      if (!word) return [];
      const answer = outcome === "solved" ? typedAnswer : word.answer;
      return [{ word, outcome, answer }];
    }),
    skippedReview: skipped.flatMap((w) => {
      const word = byId.get(w.wordId);
      return word ? [word] : [];
    }),
  };
}
