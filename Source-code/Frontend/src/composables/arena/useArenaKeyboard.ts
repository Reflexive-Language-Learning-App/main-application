import { onBeforeUnmount, onMounted, ref } from "vue";
import { isConsumedKey, toKeyInput, type KeyInput, type Layout } from "@/lib/arena";

/** The sprint and warm-up share mapping and highlights, but own their controls. */
export function useArenaKeyboard(
  layout: Layout,
  glowMs: number,
  handle: (key: KeyInput) => void,
  options: { onShift?: (held: boolean) => void; highlightTab?: boolean } = {},
) {
  const glow = ref<string[]>([]);
  const timers = new Map<string, ReturnType<typeof setTimeout>>();

  function light(code: string) {
    clearTimeout(timers.get(code));
    glow.value = [...glow.value.filter(key => key !== code), code];
    timers.set(code, setTimeout(() => {
      timers.delete(code);
      glow.value = glow.value.filter(key => key !== code);
    }, glowMs));
  }

  function keydown(event: KeyboardEvent) {
    options.onShift?.(event.shiftKey);
    const input = toKeyInput(event);
    if (!input) return;
    if (isConsumedKey(layout, input.code)) {
      event.preventDefault();
      if (input.code !== "Tab" || options.highlightTab) light(input.code);
    }
    handle(input);
  }

  function keyup(event: KeyboardEvent) {
    options.onShift?.(event.shiftKey);
  }

  function stop() {
    window.removeEventListener("keydown", keydown);
    window.removeEventListener("keyup", keyup);
    for (const timer of timers.values()) clearTimeout(timer);
    timers.clear();
    glow.value = [];
  }

  onMounted(() => {
    window.addEventListener("keydown", keydown);
    if (options.onShift) window.addEventListener("keyup", keyup);
  });
  onBeforeUnmount(stop);
  return { glow, stop };
}
