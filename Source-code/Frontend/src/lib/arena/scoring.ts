import { effortUnits } from "./effort";
import type { ArenaWord, RunScore, ScoredWord } from "./types";

function rankedSkipCost(word: ScoredWord, prompt?: ArenaWord): number {
  const units = prompt?.accepted_answers
    .filter(Boolean)
    .map((answer) => effortUnits(answer, "es"));
  const minimum = units?.length ? Math.min(...units) : word.canonicalEffortUnits;
  return Math.max(2, Math.ceil(minimum / 2));
}

/**
 * Run score (proposal §5; ladder §3.4).
 *
 * - Only SOLVED words add units and count their deletions toward accuracy.
 * - Skips cost half the least accepted effort, rounded up (minimum 2). Deletions are
 *   logged elsewhere but never counted here (a skip is not punished twice).
 * - "unfinished" words (half-typed when the timer ends) are ignored completely.
 *
 * Net score is `solved × accuracy − penalty`, which algebraically equals
 * `(solved² − penalty × den) / den` with `den = solved + deleted`. It is computed
 * with INTEGER math so no float error can flip a half-point, then rounded half up.
 */
export function scoreRun(
  words: readonly ScoredWord[],
  prompts?: ReadonlyMap<string, ArenaWord>,
): RunScore {
  let solvedUnits = 0;
  let deletedUnits = 0;
  let wordsSolved = 0;
  let skips = 0;
  let skipPenalty = 0;

  for (const word of words) {
    if (word.outcome === "solved") {
      wordsSolved += 1;
      solvedUnits += effortUnits(word.typedAnswer, "es");
      deletedUnits += word.deletedUnits;
    } else if (word.outcome === "skipped") {
      skips += 1;
      skipPenalty += rankedSkipCost(word, prompts?.get(word.wordId));
    }
  }

  const den = solvedUnits + deletedUnits;
  const accuracy = den === 0 ? 1 : solvedUnits / den;

  const num = solvedUnits * solvedUnits - skipPenalty * den;
  const netScore = num <= 0 ? 0 : Math.floor((2 * num + den) / (2 * den)); // half up

  return { solvedUnits, deletedUnits, accuracy, skips, skipPenalty, wordsSolved, netScore };
}
