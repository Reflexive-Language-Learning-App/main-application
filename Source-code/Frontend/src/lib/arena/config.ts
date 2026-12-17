// Every Stage 2 tunable lives here, in one place (ladder §4). Nothing else in the
// arena code may hard-code a duration, cooldown or threshold.

export interface ArenaConfig {
  /** Length of the 3-2-1 countdown before a sprint starts. */
  readonly countdownMs: number;
  /** After a Tab skip, further skips are ignored for this long (accidental double-skip guard). */
  readonly skipCooldownMs: number;
  /** Page hidden for MORE than this in total (visibilitychange) voids the run. */
  readonly hiddenVoidMs: number;
  /** How long the "Press Esc again to quit" banner stays armed. */
  readonly quitBannerMs: number;
  /** Selectable sprint lengths, in seconds. */
  readonly durationsS: readonly number[];
  readonly defaultDurationS: number;
  /** How long a keycap glows after a key press. */
  readonly keyGlowMs: number;
  /** How often the UI re-reads the (timestamp-based) clock. A redraw rate only — never the time source. */
  readonly uiTickMs: number;
  /**
   * Unranked skips carry no deduction (proposal §5.2); Ranked will flip this on in a later stage.
   * Skips are still counted and shown either way.
   */
  readonly applySkipPenalty: boolean;
  /** The ONE localStorage key Arena is allowed to use (keyboard display mode). */
  readonly keyboardModeStorageKey: string;
}

export const ARENA_CONFIG: ArenaConfig = Object.freeze({
  countdownMs: 3000,
  skipCooldownMs: 250,
  hiddenVoidMs: 1500,
  quitBannerMs: 2000,
  durationsS: Object.freeze([30, 60]),
  defaultDurationS: 30,
  keyGlowMs: 150,
  uiTickMs: 50,
  applySkipPenalty: false,
  keyboardModeStorageKey: "arena.keyboardMode",
});
