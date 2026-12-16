import { ref, watch, type Ref } from "vue";

import { ARENA_CONFIG } from "@/lib/arena/config";
import { DEFAULT_KEYBOARD_MODE, parseKeyboardMode, type KeyboardMode } from "@/lib/arena/keyboard-mode";

// The ONLY thing Arena persists (ladder §4): the keyboard display mode, in
// localStorage under `arena.keyboardMode`. Storage can be unavailable or throw
// (Safari private mode, blocked cookies), so every access is guarded and the
// feature simply falls back to the default.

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
