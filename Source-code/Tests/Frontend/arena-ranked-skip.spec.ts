import { describe, expect, it } from "vitest";
import { ARENA_CONFIG } from "../../Frontend/src/lib/arena/config";
import { summarizeRun } from "../../Frontend/src/lib/arena/results";
import type { ArenaWord } from "../../Frontend/src/lib/arena/types";

function result(answers: string[], units: number, typed: string, ranked = true) {
  const prompt: ArenaWord = {
    id: "skip", prompt: "to find", pos: "verb", context_hint: null,
    answer: answers[0]!, accepted_answers: answers, effort_units: units,
  };
  return summarizeRun({
    durationMs: 60000,
    words: [
      { wordId: "solve", outcome: "solved", typedAnswer: typed, deletedUnits: 0, canonicalEffortUnits: units },
      { wordId: "skip", outcome: "skipped", typedAnswer: "e", deletedUnits: 4, canonicalEffortUnits: units },
    ],
  }, [prompt, { ...prompt, id: "solve" }], { ...ARENA_CONFIG, applySkipPenalty: ranked });
}

describe("Ranked skip effort", () => {
  it("charges the same for either canonical synonym and scores the typed answer", () => {
    for (const answers of [["encontrar", "hallar"], ["hallar", "encontrar"]]) {
      const units = answers[0]!.length;
      expect(result(answers, units, "hallar")).toMatchObject({
        solvedUnits: 6, deletedUnits: 0, skipPenalty: 3, netScore: 3,
      });
      expect(result(answers, units, "encontrar")).toMatchObject({
        solvedUnits: 9, skipPenalty: 3, netScore: 6,
      });
    }
  });

  it("counts accent keystrokes, rounds up and retains the floor", () => {
    expect(result(["canción", "música"], 8, "música").skipPenalty).toBe(4);
    expect(result(["ir"], 2, "ir").skipPenalty).toBe(2);
  });

  it("keeps Unranked free of skip deductions", () => {
    expect(result(["encontrar", "hallar"], 9, "hallar", false)).toMatchObject({
      skips: 1, skipPenalty: 0, netScore: 6,
    });
  });
});
