import { ref, watch } from "vue";

// Per-browser display choices shared between the library and Settings.
function preference<T extends string>(name: string, choices: readonly T[], fallback: T) {
  const key = "immersion." + name;
  const value = ref<T>(fallback);
  try {
    const stored = localStorage.getItem(key) as T;
    if (choices.includes(stored)) value.value = stored;
  } catch {
    /* Browser storage is optional. */
  }
  watch(value, (next) => {
    try {
      localStorage.setItem(key, next);
    } catch {
      /* Keep in memory. */
    }
  });
  return value;
}
export const views = ["Grid", "List", "Table"] as const;
export const modes = ["Full", "Compact", "Hidden"] as const;
export const libraryView = preference("view", views, "Grid");
export const keyboardView = preference("keyboard", modes, "Compact");
export const physical = preference("es.physical", ["on", "off"] as const, "on");
