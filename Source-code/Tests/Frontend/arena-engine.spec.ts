// Stage 1 acceptance, written by the builder (new file; the oracle spec is untouched).
// Falsifiable question: is every Spanish test word — including ñ, á é í ó ú and ü —
// graded correctly with the right effort units from `event.code` sequences ALONE?
// The oracle checks hand-written cases; this drives the engine with a key sequence
// generated for every accepted answer of every fixture word, end to end.
import { describe, expect, it } from "vitest";

import {
  createInputEngine,
  effortUnits,
  esWords,
  isCorrect,
  scoreRun,
  spanishLayout,
  type KeyInput,
} from "../../Frontend/src/lib/arena";
import { keycapSymbols } from "../../Frontend/src/lib/arena/legend";

const ACUTE: Record<string, string> = { á: "KeyA", é: "KeyE", í: "KeyI", ó: "KeyO", ú: "KeyU" };

/** The physical key presses a player would make to type `text` (test-side encoder). */
function keysFor(text: string): KeyInput[] {
  const keys: KeyInput[] = [];
  for (const ch of text) {
    if (ch === "ñ") keys.push({ code: "Semicolon" });
    else if (ch === "ü") keys.push({ code: "Quote", shift: true }, { code: "KeyU" });
    else if (ch in ACUTE) keys.push({ code: "Quote" }, { code: ACUTE[ch]! });
    else keys.push({ code: `Key${ch.toUpperCase()}` });
  }
  return keys;
}

function type(keys: readonly KeyInput[]) {
  const engine = createInputEngine(spanishLayout);
  for (const k of keys) engine.handleKey(k);
  return engine;
}

describe("Stage 1 question: every word typed from event.code alone", () => {
  for (const word of esWords) {
    for (const answer of word.accepted_answers) {
      it(`${word.id}: "${answer}" is typed, graded and counted correctly`, () => {
        const keys = keysFor(answer);
        const engine = type(keys);

        expect(engine.buffer).toBe(answer);
        expect(engine.pendingAccent).toBeNull();
        expect(engine.deletedUnits).toBe(0);
        expect(isCorrect(engine.buffer, word.accepted_answers)).toBe(true);
        // Units equal the number of key presses the player actually made.
        expect(effortUnits(engine.buffer, "es")).toBe(keys.length);
      });
    }
  }

  it("the fixtures cover every special character at least once", () => {
    const all = esWords.flatMap((w) => w.accepted_answers).join("");
    for (const ch of "ñáéíóúü") expect(all).toContain(ch);
  });

  it("a typed word that lacks its accent is NOT accepted (accents are strict)", () => {
    const cafe = esWords.find((w) => w.answer === "café")!;
    expect(isCorrect(type(keysFor("cafe")).buffer, cafe.accepted_answers)).toBe(false);
  });
});

describe("engine robustness", () => {
  it("ignores codes that would resolve on Object.prototype", () => {
    for (const code of ["constructor", "__proto__", "toString", "hasOwnProperty"]) {
      const engine = type([{ code: "Quote" }, { code }, { code: "KeyA" }]);
      // the pending accent survived the ignored key, then composed with `a`
      expect(engine.buffer).toBe("á");
      expect(engine.deletedUnits).toBe(0);
    }
  });

  it("ignores key-repeat metadata (reserved for Stage 2)", () => {
    const engine = type([{ code: "KeyA", repeat: true }]);
    expect(engine.buffer).toBe("a");
  });

  it("scores a full run built from the fixtures with integer-exact rounding", () => {
    const [a, b, c] = esWords;
    const score = scoreRun([
      { wordId: a!.id, outcome: "solved", typedAnswer: a!.answer, deletedUnits: 0, canonicalEffortUnits: a!.effort_units },
      { wordId: b!.id, outcome: "skipped", typedAnswer: "", deletedUnits: 3, canonicalEffortUnits: b!.effort_units },
      { wordId: c!.id, outcome: "unfinished", typedAnswer: "", deletedUnits: 5, canonicalEffortUnits: c!.effort_units },
    ]);
    expect(score.wordsSolved).toBe(1);
    expect(score.skips).toBe(1);
    expect(score.deletedUnits).toBe(0); // deletions on skipped/unfinished words never count
    expect(score.solvedUnits).toBe(a!.effort_units);
  });
});

describe("layout data", () => {
  it("every on-screen keycap resolves to something the engine understands", () => {
    for (const row of spanishLayout.rows) {
      for (const key of row) {
        const known = key.code in spanishLayout.chars || key.code in spanishLayout.deadKeys;
        expect(known, `${key.code} has no behaviour`).toBe(true);
      }
    }
  });

  it("has the three rows, including the ; and ' keys", () => {
    expect(spanishLayout.rows).toHaveLength(3);
    const codes = spanishLayout.rows.flat().map((k) => k.code);
    expect(codes).toContain("Semicolon");
    expect(codes).toContain("Quote");
    expect(new Set(codes).size).toBe(codes.length); // no duplicate caps
  });
});

describe("keycap legends are derived from the typing tables (they cannot drift)", () => {
  const caps = spanishLayout.rows.flat();

  it("every cap's large symbol equals what the engine really produces for that key", () => {
    for (const cap of caps) {
      const { main, shifted } = keycapSymbols(spanishLayout, cap);

      if (cap.code in spanishLayout.deadKeys) {
        // dead key: the glyph shown must be the accent the engine arms (plain and Shift)
        const plain = type([{ code: cap.code }]);
        const shift = type([{ code: cap.code, shift: true }]);
        expect(main, cap.code).toBe(spanishLayout.accentGlyphs[plain.pendingAccent!]);
        expect(shifted, cap.code).toBe(spanishLayout.accentGlyphs[shift.pendingAccent!]);
      } else if (main !== undefined) {
        // character key with a special symbol: pressing it must type exactly that symbol
        expect(type([{ code: cap.code }]).buffer, cap.code).toBe(main);
      } else {
        // plain letter: nothing extra shown, and the QWERTY label is what it types
        expect(type([{ code: cap.code }]).buffer, cap.code).toBe(cap.label.toLowerCase());
      }
    }
  });

  it("pins what the player actually sees: ñ on `;`, ´ and ¨ on `'`, nothing extra on letters", () => {
    const by = (code: string) => keycapSymbols(spanishLayout, caps.find((c) => c.code === code)!);
    expect(by("Semicolon")).toEqual({ main: "ñ" });
    expect(by("Quote")).toEqual({ main: "´", shifted: "¨" });
    for (const code of ["KeyA", "KeyQ", "KeyM", "KeyU"]) expect(by(code)).toEqual({});
  });

  it("a cap for a key the layout does not know shows nothing (and cannot hit Object.prototype)", () => {
    expect(keycapSymbols(spanishLayout, { code: "constructor", label: "?" })).toEqual({});
    expect(keycapSymbols(spanishLayout, { code: "Digit1", label: "1" })).toEqual({});
  });

  it("no cap stores a hand-written symbol any more (presentation fields only)", () => {
    for (const cap of caps) expect(Object.keys(cap).sort()).toEqual(["code", "label"]);
  });
});

describe("purity: lib/arena has no Vue, DOM or network dependency", () => {
  // Vite inlines every .ts file under lib/arena as raw text, so this needs no file paths.
  const sources = import.meta.glob("../../Frontend/src/lib/arena/**/*.ts", {
    query: "?raw",
    import: "default",
    eager: true,
  }) as Record<string, string>;

  // The rule is about USING these, so a comment that merely mentions one is fine.
  const stripComments = (src: string) => src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1");
  const violations = (src: string) => {
    const code = stripComments(src);
    return [
      ...(/from\s+["']vue/.test(code) ? ["imports vue"] : []),
      ...(code.match(/\b(fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage)\b/g) ?? []),
    ];
  };

  it("the checker itself flags real uses and ignores mere mentions in comments", () => {
    expect(violations('const r = await fetch("/x");')).toEqual(["fetch"]);
    expect(violations("localStorage.setItem('a','b');")).toEqual(["localStorage"]);
    expect(violations('import { ref } from "vue";')).toEqual(["imports vue"]);
    expect(violations("// uses localStorage\n/* fetch WebSocket */\nconst a = 1;")).toEqual([]);
  });

  it("finds the engine sources (guards against the glob silently matching nothing)", () => {
    expect(Object.keys(sources).length).toBeGreaterThanOrEqual(8);
  });

  it("no source file imports vue or uses fetch/XHR/WebSocket/storage", () => {
    for (const [file, src] of Object.entries(sources)) expect(violations(src), file).toEqual([]);
  });
});
