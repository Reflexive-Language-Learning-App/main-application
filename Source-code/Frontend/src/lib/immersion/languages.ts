/** Per-language study helpers, keyed by language code. Add a language by adding an entry. */

interface LanguageInfo {
  label: string;
  /** Letters a US keyboard can't type directly; shown as buttons under the answer box. */
  specialCharacters: string[];
}

const LANGUAGES: Record<string, LanguageInfo> = {
  es: { label: "Spanish", specialCharacters: ["á", "é", "í", "ó", "ú", "ü", "ñ"] },
};

export function specialCharacters(languageCode: string | null | undefined): string[] {
  return (languageCode && LANGUAGES[languageCode]?.specialCharacters) || [];
}


export const studyLanguages = Object.entries(LANGUAGES).map(([code, { label }]) => ({ code, label }));
