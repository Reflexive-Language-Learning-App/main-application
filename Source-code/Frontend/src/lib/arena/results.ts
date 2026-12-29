import { ARENA_CONFIG, type ArenaConfig } from "./config";
import { scoreRun } from "./scoring";
import type { FinishedRun } from "./sprint";
import type { ArenaWord, RunScore, ScoredWord } from "./types";

export interface RunSummary extends RunScore {
  durationS: number;
  /** Seconds of sprint per solved word; `null` when nothing was solved. */
  secPerWord: number | null;
  /** Skipped words with their full details, in the order they were skipped. */
  skippedReview: ArenaWord[];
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
  const durationS = run.durationMs / 1000;

  return {
    ...score,
    skips: skipped.length,
    skipPenalty: config.applySkipPenalty ? score.skipPenalty : 0,
    durationS,
    secPerWord: score.wordsSolved > 0 ? durationS / score.wordsSolved : null,
    skippedReview: skipped.flatMap((w) => {
      const word = byId.get(w.wordId);
      return word ? [word] : [];
    }),
  };
}
