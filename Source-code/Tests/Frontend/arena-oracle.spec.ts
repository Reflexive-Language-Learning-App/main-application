// Independent acceptance oracle for Reflex Arena Stage 1 (generated outside this
// repo from a separate reference). Do not edit the expectations: if one looks wrong,
// stop and report it. Place at Source-code/Tests/Frontend/arena-oracle.spec.ts.
import { describe, expect, it } from "vitest";

import {
  createInputEngine,
  effortUnits,
  esWords,
  isCorrect,
  normalizeAnswer,
  scoreRun,
  spanishLayout,
} from "../../Frontend/src/lib/arena";
import effortVectors from "../../Frontend/src/lib/arena/fixtures/effort-vectors.json";
import wordsJson from "../../Frontend/src/lib/arena/fixtures/es-words.json";
import gradingCases from "./arena-oracle/grading-cases.json";
import keystrokeCases from "./arena-oracle/keystroke-cases.json";
import scoreCases from "./arena-oracle/score-cases.json";

describe("oracle: effortUnits", () => {
  for (const v of effortVectors) {
    it(`${JSON.stringify(v.typed)} = ${v.units}`, () => {
      expect(effortUnits(v.typed, "es")).toBe(v.units);
    });
  }
});

describe("oracle: input engine", () => {
  for (const c of keystrokeCases) {
    it(c.name, () => {
      const engine = createInputEngine(spanishLayout);
      for (const k of c.keys) engine.handleKey(k);
      expect({
        buffer: engine.buffer,
        pendingAccent: engine.pendingAccent,
        deletedUnits: engine.deletedUnits,
      }).toEqual(c.expected);
    });
  }
  it("reset() clears buffer, pending accent and deleted units", () => {
    const engine = createInputEngine(spanishLayout);
    for (const k of [{ code: "Quote" }, { code: "KeyT" }, { code: "KeyA" }]) engine.handleKey(k);
    engine.reset();
    expect({ b: engine.buffer, p: engine.pendingAccent, d: engine.deletedUnits }).toEqual({ b: "", p: null, d: 0 });
  });
});

describe("oracle: grading", () => {
  for (const c of gradingCases.isCorrect) {
    it(`isCorrect(${JSON.stringify(c.typed)}, ${JSON.stringify(c.accepted)}) = ${c.expected}`, () => {
      expect(isCorrect(c.typed, c.accepted)).toBe(c.expected);
    });
  }
  for (const c of gradingCases.normalizeAnswer) {
    it(`normalizeAnswer(${JSON.stringify(c.input)})`, () => {
      expect(normalizeAnswer(c.input)).toBe(c.output);
    });
  }
});

describe("oracle: scoreRun", () => {
  for (const c of scoreCases) {
    it(c.name, () => {
      const got = scoreRun(c.words as never);
      expect(got.accuracy).toBeCloseTo(c.expected.accuracy, 6);
      const { accuracy: _a, ...rest } = got;
      const { accuracy: _b, ...expRest } = c.expected;
      expect(rest).toEqual(expRest);
    });
  }
});

describe("oracle: fixtures", () => {
  it("esWords is exactly the 50 oracle words", () => {
    expect(esWords).toEqual(wordsJson);
    expect(esWords).toHaveLength(50);
  });
  it("every word's canonical units match effortUnits and the answer is accepted", () => {
    for (const w of esWords) {
      expect(effortUnits(w.answer, "es")).toBe(w.effort_units);
      expect(isCorrect(w.answer, w.accepted_answers)).toBe(true);
    }
  });
});
