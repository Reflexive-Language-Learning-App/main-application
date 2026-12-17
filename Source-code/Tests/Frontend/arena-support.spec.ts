// Stage 2 supporting pure modules: results aggregation, word queue, drill + derived
// hints, key-event filtering, and the one-config-object rule.
import { describe, expect, it } from "vitest";

import { esWords, spanishLayout, type ScoredWord } from "../../Frontend/src/lib/arena";
import { ARENA_CONFIG } from "../../Frontend/src/lib/arena/config";
import { createDrill, DRILL_TARGETS, specialKeyGuide, stepsFor, typingSteps } from "../../Frontend/src/lib/arena/drill";
import { isConsumedKey, toKeyInput } from "../../Frontend/src/lib/arena/keyboard-event";
import { summarizeRun } from "../../Frontend/src/lib/arena/results";
import { createSeededRng, createWordQueue, shuffle } from "../../Frontend/src/lib/arena/shuffle";

const RANKED = { ...ARENA_CONFIG, applySkipPenalty: true };

function solved(n: number, units: number, deletedUnits = 0): ScoredWord[] {
  return Array.from({ length: n }, (_, i) => ({
    wordId: esWords[i % esWords.length]!.id,
    outcome: "solved" as const,
    typedAnswer: "a".repeat(units),
    deletedUnits,
    canonicalEffortUnits: units,
  }));
}
function skipped(ids: string[], units = 6): ScoredWord[] {
  return ids.map((wordId) => ({ wordId, outcome: "skipped" as const, typedAnswer: "", deletedUnits: 4, canonicalEffortUnits: units }));
}

describe("results aggregation", () => {
  it("reproduces the ladder's worked example: 38 solved ×6 units, 2 skipped, 12 deleted → 211", () => {
    // 38 solved words at 6 units = 228 units; 12 deleted units spread over solved words.
    const words = [...solved(38, 6), ...skipped(["a", "b"])];
    words[0]!.deletedUnits = 12;
    const run = { words: [...words, { wordId: "c", outcome: "unfinished" as const, typedAnswer: "", deletedUnits: 9, canonicalEffortUnits: 6 }], durationMs: 60_000 };

    const s = summarizeRun(run, esWords, RANKED);
    expect(s.solvedUnits).toBe(228);
    expect(s.deletedUnits).toBe(12); // skipped (4 each) and unfinished (9) deletions excluded
    expect(s.accuracy).toBeCloseTo(0.95, 10);
    expect(s.skipPenalty).toBe(6); // 2 × max(2, ceil(6/2)=3)
    expect(s.netScore).toBe(211);
  });

  it("Unranked: skips are counted and shown but carry NO deduction", () => {
    const run = { words: [...solved(38, 6), ...skipped(["a", "b"])], durationMs: 60_000 };
    run.words[0]!.deletedUnits = 12;
    const s = summarizeRun(run, esWords); // default config = Unranked
    expect(s.skips).toBe(2);
    expect(s.skipPenalty).toBe(0);
    expect(s.netScore).toBe(217); // round(228 × 0.95) = round(216.6)
  });

  it("sec/word, words solved, accuracy and duration", () => {
    const s = summarizeRun({ words: solved(10, 5, 1), durationMs: 30_000 }, esWords);
    expect(s.wordsSolved).toBe(10);
    expect(s.secPerWord).toBe(3);
    expect(s.durationS).toBe(30);
    expect(s.accuracy).toBeCloseTo(50 / 60, 10);
  });

  it("an empty or all-skipped run scores 0 with no division by zero", () => {
    const none = summarizeRun({ words: [], durationMs: 30_000 }, esWords);
    expect(none).toMatchObject({ netScore: 0, wordsSolved: 0, secPerWord: null, accuracy: 1, skips: 0 });
    const allSkipped = summarizeRun({ words: skipped([esWords[0]!.id, esWords[1]!.id]), durationMs: 30_000 }, esWords);
    expect(allSkipped).toMatchObject({ netScore: 0, wordsSolved: 0, secPerWord: null, skips: 2 });
  });

  it("the skipped-word review lists the real words in the order they were skipped, ignoring unknown ids", () => {
    const [a, b, c] = esWords;
    const s = summarizeRun({ words: skipped([c!.id, "not-a-word", a!.id, b!.id]), durationMs: 30_000 }, esWords);
    expect(s.skippedReview.map((w) => w.id)).toEqual([c!.id, a!.id, b!.id]);
    expect(s.skips).toBe(4); // the unknown id still counted as a skip
  });
});

describe("word queue", () => {
  it("shuffles without repeats: one full pass visits every word exactly once", () => {
    const q = createWordQueue(esWords, createSeededRng(7));
    const seen = Array.from({ length: esWords.length }, () => q.next().id);
    expect(new Set(seen).size).toBe(esWords.length);
  });

  it("is a real shuffle (not the fixture order) and is reproducible from a seed", () => {
    const a = shuffle(esWords, createSeededRng(1)).map((w) => w.id);
    const b = shuffle(esWords, createSeededRng(1)).map((w) => w.id);
    const c = shuffle(esWords, createSeededRng(2)).map((w) => w.id);
    expect(a).toEqual(b);
    expect(a).not.toEqual(esWords.map((w) => w.id));
    expect(a).not.toEqual(c);
    expect(esWords.map((w) => w.id)).toEqual(esWords.map((w) => w.id).slice()); // input untouched
  });

  it("starts a fresh pass when the pool runs out, never repeating the word just shown", () => {
    const q = createWordQueue(esWords, createSeededRng(3));
    let prev = q.next().id;
    for (let i = 1; i < esWords.length * 4; i++) {
      const id = q.next().id;
      expect(id, `repeat at ${i}`).not.toBe(prev);
      prev = id;
    }
  });

  it("copes with a one-word pool and rejects an empty one", () => {
    const q = createWordQueue([esWords[0]!]);
    expect(q.next().id).toBe(esWords[0]!.id);
    expect(q.next().id).toBe(esWords[0]!.id);
    expect(() => createWordQueue([])).toThrow();
  });
});

describe("hints and cheat-sheet are derived from the layout", () => {
  it("steps for each special character", () => {
    expect(typingSteps(spanishLayout, "ñ")).toEqual([{ code: "Semicolon", label: ";", shift: false }]);
    expect(typingSteps(spanishLayout, "á")).toEqual([
      { code: "Quote", label: "'", shift: false },
      { code: "KeyA", label: "A", shift: false },
    ]);
    expect(typingSteps(spanishLayout, "ü")).toEqual([
      { code: "Quote", label: "'", shift: true },
      { code: "KeyU", label: "U", shift: false },
    ]);
    expect(typingSteps(spanishLayout, "q")).toEqual([{ code: "KeyQ", label: "Q", shift: false }]);
    expect(typingSteps(spanishLayout, "ç")).toBeNull();
    expect(stepsFor(spanishLayout, "año")).toHaveLength(3);
    expect(stepsFor(spanishLayout, "pingüino")).toHaveLength(9); // ü costs two presses
  });

  it("cheat-sheet lists exactly ñ, á é í ó ú, ü in that order", () => {
    expect(specialKeyGuide(spanishLayout).map((g) => g.char).join("")).toBe("ñáéíóúü");
  });
});

describe("warm-up drill", () => {
  const press = (drill: ReturnType<typeof createDrill>, text: string) => {
    for (const step of stepsFor(spanishLayout, text)!) drill.handleKey({ code: step.code, shift: step.shift });
  };

  it("has the 10 proposed prompts", () => {
    expect([...DRILL_TARGETS]).toEqual(["ñ", "á", "é", "í", "ó", "ú", "ü", "año", "café", "pingüino"]);
  });

  it("completes when every prompt is typed from the real keys", () => {
    const drill = createDrill(spanishLayout);
    expect(drill.total).toBe(10);
    for (const target of DRILL_TARGETS) {
      expect(drill.target).toBe(target);
      press(drill, target);
    }
    expect(drill.done).toBe(true);
    expect(drill.nextKey()).toBeNull();
  });

  it("points at the next key, including the vowel after a pending accent", () => {
    const drill = createDrill(spanishLayout, ["café"]);
    expect(drill.nextKey()?.code).toBe("KeyC");
    drill.handleKey({ code: "KeyC" });
    drill.handleKey({ code: "KeyA" });
    drill.handleKey({ code: "KeyF" });
    expect(drill.nextKey()?.code).toBe("Quote");
    drill.handleKey({ code: "Quote" });
    expect(drill.pendingAccent).toBe("acute");
    expect(drill.nextKey()?.code).toBe("KeyE");
  });

  it("says nothing when the buffer is off track, and Backspace gets it back", () => {
    const drill = createDrill(spanishLayout, ["año"]);
    drill.handleKey({ code: "KeyB" });
    expect(drill.nextKey()).toBeNull();
    drill.handleKey({ code: "Backspace" });
    expect(drill.nextKey()?.code).toBe("KeyA");
  });

  it("can be skipped prompt by prompt and ignores keys once finished", () => {
    const drill = createDrill(spanishLayout, ["ñ", "á"]);
    drill.skip();
    expect(drill.index).toBe(1);
    drill.skip();
    expect(drill.done).toBe(true);
    drill.skip();
    drill.handleKey({ code: "KeyA" });
    expect(drill.index).toBe(2);
    expect(drill.buffer).toBe("");
  });
});

describe("key events", () => {
  const ev = (over: Partial<Parameters<typeof toKeyInput>[0]>) => ({
    code: "KeyA", shiftKey: false, repeat: false, ctrlKey: false, metaKey: false, altKey: false, ...over,
  });

  it("maps a plain key and keeps Shift and repeat", () => {
    expect(toKeyInput(ev({ shiftKey: true, repeat: true, code: "Quote" }))).toEqual({ code: "Quote", shift: true, repeat: true });
  });

  it("leaves Ctrl, Cmd and Alt combinations to the browser", () => {
    for (const mod of ["ctrlKey", "metaKey", "altKey"] as const) expect(toKeyInput(ev({ [mod]: true }))).toBeNull();
  });

  it("consumes layout keys, Backspace, Tab and Space — and nothing else", () => {
    for (const code of ["KeyA", "Semicolon", "Quote", "Backspace", "Tab", "Space"]) expect(isConsumedKey(spanishLayout, code)).toBe(true);
    for (const code of ["Escape", "F5", "Digit1", "Enter", "ArrowLeft", "constructor"]) expect(isConsumedKey(spanishLayout, code)).toBe(false);
  });
});

describe("config", () => {
  it("is one frozen object holding every Stage 2 tunable", () => {
    expect(Object.isFrozen(ARENA_CONFIG)).toBe(true);
    expect(ARENA_CONFIG).toMatchObject({
      countdownMs: 3000, skipCooldownMs: 250, hiddenVoidMs: 1500, quitBannerMs: 2000, keyboardModeStorageKey: "arena.keyboardMode",
    });
    expect([...ARENA_CONFIG.durationsS]).toEqual([30, 60]);
  });
});
