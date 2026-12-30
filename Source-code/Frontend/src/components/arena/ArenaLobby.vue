<script setup lang="ts">
// Lobby: Spanish and sprint mode, 30 s / 60 s, keyboard display mode,
// the special-key cheat-sheet and the optional warm-up drill.
import {
  spanishLayout, ARENA_CONFIG, specialKeyGuide, KEYBOARD_MODES, type KeyboardMode,
} from "@/lib/arena";

import ArenaKeyboard from "./ArenaKeyboard.vue";

defineProps<{ connected?: boolean }>();
const ranked = defineModel<boolean>("ranked", { default: false });
const durationS = defineModel<number>("durationS", { required: true });
const keyboardMode = defineModel<KeyboardMode>("keyboardMode", { required: true });
defineEmits<{ start: []; drill: [] }>();

const guide = specialKeyGuide(spanishLayout);
const MODE_LABEL: Record<KeyboardMode, string> = { beginner: "Beginner", compact: "Compact", hidden: "Hidden" };
// Keep the key positions and resulting characters tied to the input layout.
const groups = [
  { title: "Spanish N", entries: guide.filter(g => g.steps.length === 1) },
  { title: "Accented vowels", entries: guide.filter(g => g.steps.length > 1 && !g.steps[0]?.shift) },
  { title: "Diaeresis", entries: guide.filter(g => g.steps[0]?.shift) },
];
</script>

<template>
  <div class="mx-auto w-full max-w-4xl text-center" data-testid="arena-lobby">
    <header class="mb-7">
      <p class="ra-label">English → <span data-testid="arena-language">Spanish</span></p>
      <h1 class="my-2 text-4xl font-semibold tracking-tight sm:text-5xl">Reflex Arena</h1>
      <p class="text-muted">Type the Spanish word for each English prompt.</p>
    </header>

    <div class="ra-strip">
      <fieldset v-if="connected">
        <legend>Mode</legend>
        <div class="ra-options">
          <label v-for="choice in [false, true]" :key="String(choice)">
            <input type="radio" name="arena-mode" v-model="ranked" :value="choice"
              @change="choice && (durationS = 60)" />
            <span :data-testid="choice ? 'arena-ranked' : 'arena-mode'">{{ choice ? 'Ranked' : 'Unranked' }}</span>
          </label>
        </div>
      </fieldset>
      <div v-else>
        <p class="ra-label">Practice</p>
        <p class="py-2" data-testid="arena-mode">Unranked Timed</p>
      </div>
      <fieldset>
        <legend>Duration</legend>
        <div class="ra-options">
          <label v-for="s in ARENA_CONFIG.durationsS" :key="s">
            <input v-model="durationS" type="radio" name="arena-duration" :value="s"
              :disabled="ranked && s !== 60" :data-testid="`arena-duration-${s}`" />
            <span>{{ s }}s</span>
          </label>
        </div>
      </fieldset>
      <fieldset>
        <legend>Keyboard guide</legend>
        <div class="ra-options">
          <label v-for="m in KEYBOARD_MODES" :key="m">
            <input v-model="keyboardMode" type="radio" name="arena-keyboard-mode" :value="m"
              :data-testid="`arena-kbmode-${m}`" />
            <span>{{ MODE_LABEL[m] }}</span>
          </label>
        </div>
      </fieldset>
    </div>
    <p class="my-4 text-sm text-muted" role="status">
      <template v-if="!connected">Practice only · Results aren’t saved.</template>
      <template v-else-if="ranked">60s only · Verified email required · Skips cost points · Results saved</template>
      <template v-else>Skips are free · Results saved</template>
    </p>
    <div class="ra-actions">
      <button class="ra-primary" data-testid="arena-start" @click="$emit('start')">Start {{ durationS }}s sprint</button>
      <button data-testid="arena-drill-open" @click="$emit('drill')">Warm-up drill</button>
    </div>
    <p class="my-5 text-sm text-muted"><kbd>Tab</kbd> skip · <kbd>Esc</kbd> twice to quit · Keep this tab visible</p>
    <section class="mt-7 border-t border-line pt-5">
      <h2 class="ra-label">Spanish keyboard guide</h2>
      <p class="mt-2 text-sm text-muted">Use US key positions. “+” means together. “→” means release, then press the next key.</p>
      <ul class="my-5 grid gap-3 md:grid-cols-[1fr_1.5fr_1fr]" data-testid="arena-cheatsheet">
        <li v-for="group in groups" :key="group.title" class="rounded-xl border border-line bg-surface px-2 py-4">
          <h3 class="text-sm font-medium text-muted">{{ group.title }}</h3>
          <p class="my-2 font-display text-3xl font-semibold text-[#cec5ff]" lang="es">
            {{ group.entries.map(entry => entry.char).join(" ") }}
          </p>
          <div v-if="group.entries[0]" class="flex flex-wrap items-center justify-center gap-1.5">
            <template v-if="group.entries[0].steps[0]?.shift"><kbd>Shift</kbd> + </template>
            <kbd>{{ group.entries[0].steps[0]?.label }}</kbd>
            <template v-if="group.entries[0].steps.length > 1">
              <span aria-hidden="true">→</span><span class="sr-only">then</span>
              <kbd v-for="entry in group.entries" :key="entry.char">{{ entry.steps[1]?.label }}</kbd>
            </template>
          </div>
          <p class="mt-3 text-sm text-muted">
            <template v-if="group.entries.length > 1">Press apostrophe, then one vowel.</template>
            <template v-else-if="group.entries[0]?.steps[0]?.shift">Release both keys before U.</template>
            <template v-else>Press the semicolon key.</template>
          </p>
        </li>
      </ul>
      <div class="overflow-x-auto"><ArenaKeyboard :layout="spanishLayout" :mode="keyboardMode" hide-compact-hint /></div>
    </section>
  </div>
</template>

<style scoped>
.ra kbd {
  display: inline-grid;
  place-items: center;
  min-width: 2rem;
  min-height: 2rem;
  background: #141a33;
  border-bottom-width: 3px;
  font-weight: 600;
}
</style>
