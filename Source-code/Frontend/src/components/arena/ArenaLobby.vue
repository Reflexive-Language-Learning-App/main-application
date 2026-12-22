<script setup lang="ts">
// Lobby: Spanish and sprint mode, 30 s / 60 s, keyboard display mode,
// the special-key cheat-sheet and the optional warm-up drill.
import { spanishLayout } from "@/lib/arena";
import { ARENA_CONFIG } from "@/lib/arena/config";
import { specialKeyGuide } from "@/lib/arena/drill";
import { KEYBOARD_MODES, type KeyboardMode } from "@/lib/arena/keyboard-mode";

import ArenaKeyboard from "./ArenaKeyboard.vue";

defineProps<{ connected?: boolean }>();
const ranked = defineModel<boolean>("ranked", { default: false });
const durationS = defineModel<number>("durationS", { required: true });
const keyboardMode = defineModel<KeyboardMode>("keyboardMode", { required: true });
defineEmits<{ start: []; drill: [] }>();

const guide = specialKeyGuide(spanishLayout);
const MODE_LABEL: Record<KeyboardMode, string> = { beginner: "Beginner", compact: "Compact", hidden: "Hidden" };
const MODE_HELP: Record<KeyboardMode, string> = {
  beginner: "all keys",
  compact: "only the special keys",
  hidden: "no keyboard",
};
const stepText = (steps: { label: string; shift: boolean }[]) =>
  steps.map((s) => (s.shift ? `Shift + ${s.label}` : s.label)).join(" then ");
</script>

<template>
  <div class="mx-auto flex w-full max-w-3xl flex-col gap-6" data-testid="arena-lobby">
    <header>
      <h1 class="font-display text-3xl font-semibold text-ink">Reflex Arena</h1>
      <p class="mt-1 text-sm text-muted">Type the Spanish word for each English prompt, as fast as you can. {{ connected ? "Your score is saved after the sprint." : "Practice run — nothing is saved or ranked." }}</p>
    </header>

    <section class="grid gap-4 rounded-lg border border-line bg-surface p-4 sm:grid-cols-2">
      <div>
        <p class="text-xs uppercase tracking-widest text-muted">Language</p>
        <p class="text-ink" data-testid="arena-language">Spanish</p>
      </div>
      <div>
        <p class="text-xs uppercase tracking-widest text-muted">Mode</p>
        <label v-if="connected" class="flex items-center gap-2">
          <input v-model="ranked" type="checkbox" @change="durationS = ranked ? 60 : durationS" />
          Ranked · 60s
        </label>
        <p v-if="connected && ranked" class="text-sm text-muted">Verified email required. Skips cost points. Leaderboard coming later.</p>
        <p v-else class="text-ink" data-testid="arena-mode">Unranked Timed</p>
      </div>

      <fieldset>
        <legend class="mb-2 text-xs uppercase tracking-widest text-muted">Length</legend>
        <div class="flex gap-4">
          <label v-for="s in ARENA_CONFIG.durationsS" :key="s" class="flex items-center gap-2 text-ink">
            <input v-model="durationS" :disabled="ranked && s !== 60" type="radio" name="arena-duration" :value="s" :data-testid="`arena-duration-${s}`" />
            {{ s }}s
          </label>
        </div>
      </fieldset>

      <fieldset>
        <legend class="mb-2 text-xs uppercase tracking-widest text-muted">On-screen keyboard</legend>
        <div class="flex flex-wrap gap-x-4 gap-y-1">
          <label v-for="m in KEYBOARD_MODES" :key="m" class="flex items-center gap-2 text-ink">
            <input v-model="keyboardMode" type="radio" name="arena-keyboard-mode" :value="m" :data-testid="`arena-kbmode-${m}`" />
            {{ MODE_LABEL[m] }}<span class="text-xs text-muted">({{ MODE_HELP[m] }})</span>
          </label>
        </div>
      </fieldset>
    </section>

    <section class="rounded-lg border border-line bg-surface p-4">
      <h2 class="font-display text-lg text-ink">Special keys</h2>
      <p class="mb-3 text-sm text-muted">Use the physical key positions of a US keyboard — no language switching needed.</p>
      <ul class="grid grid-cols-2 gap-x-6 gap-y-1 text-sm sm:grid-cols-4" data-testid="arena-cheatsheet">
        <li v-for="g in guide" :key="g.char" class="flex items-baseline gap-2 text-ink">
          <span class="font-mono text-lg">{{ g.char }}</span>
          <span class="text-muted">{{ stepText(g.steps) }}</span>
        </li>
      </ul>
      <div class="mt-4 overflow-x-auto"><ArenaKeyboard :layout="spanishLayout" :mode="keyboardMode" /></div>
    </section>

    <div class="flex flex-wrap items-center gap-3">
      <button
        type="button"
        class="rounded-md bg-accent px-5 py-2 font-medium text-white hover:bg-accent-strong"
        data-testid="arena-start"
        @click="$emit('start')"
      >
        Start {{ durationS }}s sprint
      </button>
      <button
        type="button"
        class="rounded-md border border-line px-4 py-2 text-ink hover:border-accent"
        data-testid="arena-drill-open"
        @click="$emit('drill')"
      >
        Warm-up drill (optional)
      </button>
      <p class="text-xs text-muted">Tab skips a word · Esc twice quits · keep this tab visible while you type</p>
    </div>
  </div>
</template>
