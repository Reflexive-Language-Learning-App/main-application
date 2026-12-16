import { createInputEngine } from "./input-engine";
import type { Accent, InputEngine, KeyInput, Layout, PendingAccent } from "./types";

// Optional warm-up drill (ladder §4, "proposed"): ~10 untimed, unscored prompts that
// teach the special keys. Hints are DERIVED from the layout tables — nothing about
// which key makes ñ or á is written down a second time.

export const DRILL_TARGETS: readonly string[] = [
  "ñ", "á", "é", "í", "ó", "ú", "ü", "año", "café", "pingüino",
];

/** One physical key press needed to type a character. */
export interface KeyStep {
  code: string;
  /** The QWERTY label printed on that key. */
  label: string;
  shift: boolean;
}

function labelFor(layout: Layout, code: string): string {
  return layout.rows.flat().find((k) => k.code === code)?.label ?? code;
}

/** The key presses that type ONE character, or `null` if the layout cannot type it. */
export function typingSteps(layout: Layout, char: string): KeyStep[] | null {
  for (const [code, typed] of Object.entries(layout.chars)) {
    if (typed === char) return [{ code, label: labelFor(layout, code), shift: false }];
  }
  for (const accent of Object.keys(layout.compose) as Accent[]) {
    const table = layout.compose[accent];
    const base = Object.keys(table).find((b) => table[b] === char);
    if (base === undefined) continue;

    const dead = Object.entries(layout.deadKeys).find(
      ([, def]) => def.plain === accent || def.shifted === accent,
    );
    const baseStep = typingSteps(layout, base);
    if (!dead || !baseStep) return null;
    const [code, def] = dead;
    return [{ code, label: labelFor(layout, code), shift: def.plain !== accent }, ...baseStep];
  }
  return null;
}

/** The key presses that type a whole string (each character's steps, in order). */
export function stepsFor(layout: Layout, text: string): KeyStep[] | null {
  const out: KeyStep[] = [];
  for (const char of text) {
    const steps = typingSteps(layout, char);
    if (!steps) return null;
    out.push(...steps);
  }
  return out;
}

export interface SpecialKeyGuide {
  char: string;
  steps: KeyStep[];
}

/** Every character that needs more than "press its letter": ñ, then á é í ó ú, then ü. */
export function specialKeyGuide(layout: Layout): SpecialKeyGuide[] {
  const plain = new Set(layout.rows.flat().map((k) => k.label.toLocaleLowerCase(layout.language)));
  const special: string[] = [];
  for (const typed of Object.values(layout.chars)) if (!plain.has(typed)) special.push(typed);
  for (const accent of Object.keys(layout.compose) as Accent[]) {
    special.push(...Object.values(layout.compose[accent]));
  }
  return special.flatMap((char) => {
    const steps = typingSteps(layout, char);
    return steps ? [{ char, steps }] : [];
  });
}

export interface Drill {
  readonly index: number;
  readonly total: number;
  readonly target: string;
  readonly buffer: string;
  readonly pendingAccent: PendingAccent;
  readonly done: boolean;
  /** The next key to press, or `null` when the buffer has gone off track (use Backspace). */
  nextKey(): KeyStep | null;
  handleKey(key: KeyInput): void;
  /** Move to the next prompt without finishing this one. */
  skip(): void;
}

export function createDrill(layout: Layout, targets: readonly string[] = DRILL_TARGETS): Drill {
  const engine: InputEngine = createInputEngine(layout);
  let index = 0;

  const current = () => targets[Math.min(index, targets.length - 1)] ?? "";
  const advance = () => {
    engine.reset();
    index += 1;
  };

  return {
    get index() {
      return index;
    },
    get total() {
      return targets.length;
    },
    get target() {
      return current();
    },
    get buffer() {
      return engine.buffer;
    },
    get pendingAccent() {
      return engine.pendingAccent;
    },
    get done() {
      return index >= targets.length;
    },
    nextKey() {
      if (index >= targets.length) return null;
      const target = current();
      if (!target.startsWith(engine.buffer)) return null;
      const all = stepsFor(layout, target);
      const typed = stepsFor(layout, engine.buffer);
      if (!all || !typed) return null;
      // A pending accent means the dead key is already down; the vowel is next.
      const at = typed.length + (engine.pendingAccent !== null ? 1 : 0);
      return all[at] ?? null;
    },
    handleKey(key) {
      if (index >= targets.length) return;
      engine.handleKey(key);
      if (engine.buffer === current()) advance();
    },
    skip() {
      if (index < targets.length) advance();
    },
  };
}
