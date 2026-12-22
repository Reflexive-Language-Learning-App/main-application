import { ref, watch, type Ref } from "vue";

import { ARENA_CONFIG, DEFAULT_KEYBOARD_MODE, parseKeyboardMode, type KeyboardMode } from "@/lib/arena";

// Keyboard preferences are separate from account-scoped pending runs.
// Storage can be blocked, so the default stays available in memory.
export function loadKeyboardMode(): KeyboardMode {
  try {
    return parseKeyboardMode(localStorage.getItem(ARENA_CONFIG.keyboardModeStorageKey));
  } catch {
    return DEFAULT_KEYBOARD_MODE;
  }
}

export function saveKeyboardMode(mode: KeyboardMode): void {
  try {
    localStorage.setItem(ARENA_CONFIG.keyboardModeStorageKey, mode);
  } catch {
    /* storage unavailable: the choice just won't be remembered */
  }
}

export function useKeyboardMode(): Ref<KeyboardMode> {
  const mode = ref<KeyboardMode>(loadKeyboardMode());
  watch(mode, saveKeyboardMode);
  return mode;
}
