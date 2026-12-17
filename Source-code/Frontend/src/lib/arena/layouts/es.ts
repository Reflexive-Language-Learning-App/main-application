import type { Accent, KeyLegend, Layout } from "../types";

// Spanish layout (proposal §10.2). Positions follow a real Spanish keyboard and the
// US-International layout, so the skill transfers to real typing:
//   KeyA–KeyZ → a–z · Semicolon → ñ · Quote → acute dead key · Shift+Quote → diaeresis
// Everything else (digits, Space, IntlBackslash, Tab, Esc, …) is simply not listed,
// which is what makes it ignored.

const LETTERS = "abcdefghijklmnopqrstuvwxyz";

const chars: Record<string, string> = {};
for (const letter of LETTERS) chars[`Key${letter.toUpperCase()}`] = letter;
chars.Semicolon = "ñ";

const compose: Record<Accent, Record<string, string>> = {
  acute: { a: "á", e: "é", i: "í", o: "ó", u: "ú" },
  diaeresis: { u: "ü" },
};

const letterKey = (letter: string): KeyLegend => ({
  code: `Key${letter.toUpperCase()}`,
  label: letter.toUpperCase(),
});

// ANSI-shaped, three rows — arrangement and QWERTY labels only. What each cap shows
// large (ñ on `;`, ´/¨ on `'`) is derived from `chars`/`deadKeys` by keycapSymbols().
const rows: KeyLegend[][] = [
  [..."qwertyuiop"].map(letterKey),
  [
    ...[..."asdfghjkl"].map(letterKey),
    { code: "Semicolon", label: ";" },
    { code: "Quote", label: "'" },
  ],
  [..."zxcvbnm"].map(letterKey),
];

export const spanishLayout: Layout = Object.freeze({
  language: "es" as const,
  chars: Object.freeze(chars),
  deadKeys: Object.freeze({ Quote: { plain: "acute" as const, shifted: "diaeresis" as const } }),
  compose: Object.freeze(compose),
  accentGlyphs: Object.freeze({ acute: "´", diaeresis: "¨" }),
  rows,
});
