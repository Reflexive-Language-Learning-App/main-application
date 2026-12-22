<script setup lang="ts">
// Optional warm-up drill: ~10 untimed, unscored prompts for the special keys. Skippable
// at any point. The keyboard is always shown here (it is the teaching aid) and the next
// key to press is outlined.
import { ref } from "vue";

import { spanishLayout, createDrill, type KeyStep, ARENA_CONFIG } from "@/lib/arena";
import { useArenaKeyboard } from "@/composables/arena/useArenaKeyboard";

import ArenaKeyboard from "./ArenaKeyboard.vue";

const emit = defineEmits<{ exit: [] }>();
const layout = spanishLayout;

let drill = createDrill(layout);
interface View {
  index: number;
  total: number;
  target: string;
  buffer: string;
  pendingGlyph: string | null;
  done: boolean;
  next: KeyStep | null;
}
function read(): View {
  return {
    index: drill.index,
    total: drill.total,
    target: drill.target,
    buffer: drill.buffer,
    pendingGlyph: drill.pendingAccent ? layout.accentGlyphs[drill.pendingAccent] : null,
    done: drill.done,
    next: drill.nextKey(),
  };
}
const view = ref<View>(read());
const pendingAccent = ref(drill.pendingAccent);

function sync() {
  view.value = read();
  pendingAccent.value = drill.pendingAccent;
}
function restart() {
  drill = createDrill(layout);
  sync();
}
function skip() {
  drill.skip();
  sync();
}

const { glow } = useArenaKeyboard(layout, ARENA_CONFIG.keyGlowMs, input => {
  if (input.code === "Escape") {
    if (!input.repeat) emit("exit");
    return;
  }
  if (input.code === "Tab") {
    if (!input.repeat) skip();
    return;
  }
  drill.handleKey(input);
  sync();
});
</script>

<template>
  <div class="mx-auto flex w-full max-w-2xl flex-1 flex-col items-center gap-6 text-center" data-testid="arena-drill">
    <header>
      <h1 class="font-display text-2xl font-semibold text-ink">Warm-up drill</h1>
      <p class="text-sm text-muted">Untimed and unscored. Tab skips a prompt · Esc leaves the drill.</p>
    </header>

    <template v-if="!view.done">
      <p class="text-sm text-muted" data-testid="arena-drill-progress">{{ view.index + 1 }} / {{ view.total }}</p>
      <p class="font-mono text-6xl text-ink" data-testid="arena-drill-target">{{ view.target }}</p>
      <p class="min-h-10 font-mono text-3xl text-accent" data-testid="arena-drill-buffer">{{ view.buffer }}{{ view.pendingGlyph }}</p>
      <p class="min-h-6 text-sm text-muted" data-testid="arena-drill-hint">
        <template v-if="view.next">Next: <span class="font-mono text-ink">{{ view.next.shift ? `Shift + ${view.next.label}` : view.next.label }}</span></template>
        <template v-else-if="view.buffer">Not quite — press Backspace to fix it</template>
      </p>
    </template>
    <p v-else class="text-xl text-ink" data-testid="arena-drill-done">Drill complete — nice work.</p>

    <ArenaKeyboard
      :layout="layout"
      mode="beginner"
      :glow="glow"
      :pending-accent="pendingAccent"
      :next="view.next?.code ?? null"
    />

    <div class="flex gap-3">
      <button v-if="!view.done" type="button" class="rounded-md border border-line px-4 py-2 text-ink hover:border-accent" data-testid="arena-drill-skip" @click="skip">
        Skip this one
      </button>
      <button v-else type="button" class="rounded-md border border-line px-4 py-2 text-ink hover:border-accent" data-testid="arena-drill-again" @click="restart">
        Do it again
      </button>
      <button type="button" class="rounded-md bg-accent px-4 py-2 text-white hover:bg-accent-strong" data-testid="arena-drill-exit" @click="emit('exit')">
        Back to lobby
      </button>
    </div>
  </div>
</template>
