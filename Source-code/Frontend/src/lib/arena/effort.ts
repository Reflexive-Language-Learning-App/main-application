import type { LanguageCode } from "./types";

// Effort units (proposal §2): the typing work a string costs, excluding Shift.
// Spanish: every character is 1 unit, except the vowels that need a dead-key
// accent keystroke first (á é í ó ú) and ü, which cost 2.
const TWO_UNIT_CHARS: Readonly<Record<LanguageCode, string>> = {
  es: "áéíóúü",
};

/** Units for ONE already-normalized character. */
export function charUnits(char: string, language: LanguageCode): number {
  return TWO_UNIT_CHARS[language].includes(char) ? 2 : 1;
}

/** Normalizes first (NFC + lowercase), then 1 per character, 2 for á é í ó ú ü. */
export function effortUnits(typed: string, language: LanguageCode): number {
  const text = typed.normalize("NFC").toLocaleLowerCase(language);
  let units = 0;
  for (const char of text) units += charUnits(char, language);
  return units;
}
