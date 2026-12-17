/** How much of the on-screen keyboard to show (proposal §10.3). Pure type + parsing only. */
export const KEYBOARD_MODES = ["beginner", "compact", "hidden"] as const;
export type KeyboardMode = (typeof KEYBOARD_MODES)[number];
export const DEFAULT_KEYBOARD_MODE: KeyboardMode = "beginner";

export function parseKeyboardMode(value: unknown): KeyboardMode {
  return (KEYBOARD_MODES as readonly unknown[]).includes(value) ? (value as KeyboardMode) : DEFAULT_KEYBOARD_MODE;
}
