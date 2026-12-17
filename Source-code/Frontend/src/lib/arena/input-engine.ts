import { charUnits } from "./effort";
import type { InputEngine, KeyInput, Layout, PendingAccent } from "./types";

// Key events → typed buffer, dead-key state and deleted units (ladder §3.1–3.2).
// The engine reads WHICH PHYSICAL KEY was pressed (`event.code`), never the character
// the OS printed, and looks it up in the layout table. Lookups use Object.hasOwn so a
// stray code such as "constructor" can never resolve to something on Object.prototype.

const BACKSPACE = "Backspace";

export function createInputEngine(layout: Layout): InputEngine {
  let buffer = "";
  let pendingAccent: PendingAccent = null;
  let deletedUnits = 0;

  function handleKey({ code, shift = false }: KeyInput): void {
    // Dead key (Quote / Shift+Quote). A second accent press while one is pending
    // cancels it — even if the second press differs in Shift — and starts nothing.
    if (Object.hasOwn(layout.deadKeys, code)) {
      if (pendingAccent !== null) {
        pendingAccent = null;
        deletedUnits += 1;
      } else {
        const def = layout.deadKeys[code]!;
        pendingAccent = shift ? def.shifted : def.plain;
      }
      return;
    }

    if (code === BACKSPACE) {
      if (pendingAccent !== null) {
        pendingAccent = null;
        deletedUnits += 1; // a cancelled accent is one deleted unit
      } else if (buffer !== "") {
        const chars = Array.from(buffer);
        const removed = chars.pop()!;
        buffer = chars.join("");
        deletedUnits += charUnits(removed, layout.language);
      }
      return;
    }

    // Unknown keys are ignored and — importantly — never clear a pending accent.
    if (!Object.hasOwn(layout.chars, code)) return;
    const char = layout.chars[code]!;

    if (pendingAccent !== null) {
      const table = layout.compose[pendingAccent];
      if (Object.hasOwn(table, char)) {
        buffer += table[char]!;
        pendingAccent = null;
        return;
      }
      // Non-matching key: the stray accent is dropped (1 deleted unit) and the key
      // is processed normally below.
      pendingAccent = null;
      deletedUnits += 1;
    }
    buffer += char;
  }

  return {
    handleKey,
    get buffer() {
      return buffer;
    },
    get pendingAccent() {
      return pendingAccent;
    },
    get deletedUnits() {
      return deletedUnits;
    },
    reset() {
      buffer = "";
      pendingAccent = null;
      deletedUnits = 0;
    },
  };
}
