import type { KeyLegend, Layout } from "./types";

/** What a keycap should display besides its QWERTY label. Both fields are optional. */
export interface KeycapSymbols {
  /** Large symbol: the character the key types, or the accent a dead key arms. */
  main?: string;
  /** Large symbol while Shift is held (dead keys only). */
  shifted?: string;
}

/**
 * Derives a keycap's display from the SAME tables the input engine reads, so the
 * on-screen keyboard cannot drift from what typing actually does.
 *
 *  - dead key       → main = its plain accent glyph (´), shifted = its shifted glyph (¨)
 *  - character key  → main = the typed character, but only when it differs from the
 *                     printed QWERTY label (so `;` shows ñ, while `A` shows nothing extra)
 *  - anything else  → nothing
 */
export function keycapSymbols(layout: Layout, key: KeyLegend): KeycapSymbols {
  if (Object.hasOwn(layout.deadKeys, key.code)) {
    const def = layout.deadKeys[key.code]!;
    return { main: layout.accentGlyphs[def.plain], shifted: layout.accentGlyphs[def.shifted] };
  }
  if (Object.hasOwn(layout.chars, key.code)) {
    const typed = layout.chars[key.code]!;
    if (typed !== key.label.toLocaleLowerCase(layout.language)) return { main: typed };
  }
  return {};
}
