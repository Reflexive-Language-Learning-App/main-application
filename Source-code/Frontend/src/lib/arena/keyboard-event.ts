import type { KeyInput, Layout } from "./types";

/** The slice of a DOM KeyboardEvent the engine cares about (so this file needs no DOM types). */
export interface KeyEventLike {
  code: string;
  shiftKey: boolean;
  repeat: boolean;
  ctrlKey: boolean;
  metaKey: boolean;
  altKey: boolean;
}

/**
 * Turns a keydown into engine input, or `null` when it must be left alone:
 * Ctrl/Cmd/Alt combinations are browser or OS shortcuts (Ctrl+R, Cmd+Q, Alt+letter
 * accents on macOS, AltGr on Windows) and never type into the sprint.
 *
 * IME composition is deliberately NOT filtered: the engine reads the physical
 * `code`, which is what lets it work with an IME switched on.
 */
export function toKeyInput(e: KeyEventLike): KeyInput | null {
  if (e.ctrlKey || e.metaKey || e.altKey) return null;
  return { code: e.code, shift: e.shiftKey, repeat: e.repeat };
}

/**
 * Keys the sprint consumes, so the page must not also act on them: the layout's own
 * keys (Firefox opens Quick Find on `'`; the OS may compose accents), Backspace,
 * Tab (focus would leave the page) and Space (would scroll).
 */
export function isConsumedKey(layout: Layout, code: string): boolean {
  return (
    Object.hasOwn(layout.chars, code) ||
    Object.hasOwn(layout.deadKeys, code) ||
    code === "Backspace" ||
    code === "Tab" ||
    code === "Space"
  );
}
