// Grading (proposal §10.4): NFC + case-insensitive, accents and ñ strict.
// No trimming and no accent stripping — `café` is not `cafe`.

/** NFC + lowercase (Spanish locale). */
export function normalizeAnswer(s: string): string {
  return s.normalize("NFC").toLocaleLowerCase("es");
}

/** True iff normalizeAnswer(typed) equals normalizeAnswer(a) for some accepted a. */
export function isCorrect(typed: string, acceptedAnswers: readonly string[]): boolean {
  const want = normalizeAnswer(typed);
  return acceptedAnswers.some((accepted) => normalizeAnswer(accepted) === want);
}
