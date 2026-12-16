<script setup lang="ts">
// /app/arena — Reflex Arena, Stage 2 (client-only): lobby → (drill) → countdown →
// sprint → results. Words come from the Stage 1 fixtures; there is no network call
// and nothing is stored except the keyboard display mode.
import { ref } from "vue";

import { esWords } from "@/lib/arena";
import { ARENA_CONFIG } from "@/lib/arena/config";
import { summarizeRun, type RunSummary } from "@/lib/arena/results";
import type { FinishedRun } from "@/lib/arena/sprint";

import ArenaDrill from "@/components/arena/ArenaDrill.vue";
import ArenaLobby from "@/components/arena/ArenaLobby.vue";
import ArenaResults from "@/components/arena/ArenaResults.vue";
import ArenaSprint from "@/components/arena/ArenaSprint.vue";
import { useKeyboardMode } from "./useKeyboardMode";

type Phase = "lobby" | "drill" | "sprint" | "results" | "voided";

const phase = ref<Phase>("lobby");
const durationS = ref(ARENA_CONFIG.defaultDurationS);
const keyboardMode = useKeyboardMode();
const summary = ref<RunSummary | null>(null);
const hiddenMs = ref(0);
// Bumped on every start so a new sprint is a brand-new component (fresh state machine).
const sprintKey = ref(0);

function startSprint() {
  sprintKey.value += 1;
  phase.value = "sprint";
}
function onFinished(run: FinishedRun) {
  summary.value = summarizeRun(run, esWords);
  phase.value = "results";
}
function onVoided(info: { hiddenMs: number }) {
  hiddenMs.value = info.hiddenMs;
  phase.value = "voided";
}
</script>

<template>
  <section class="flex flex-1 flex-col">
    <ArenaLobby
      v-if="phase === 'lobby'"
      v-model:duration-s="durationS"
      v-model:keyboard-mode="keyboardMode"
      @start="startSprint"
      @drill="phase = 'drill'"
    />

    <ArenaDrill v-else-if="phase === 'drill'" @exit="phase = 'lobby'" />

    <ArenaSprint
      v-else-if="phase === 'sprint'"
      :key="sprintKey"
      :words="esWords"
      :duration-s="durationS"
      :keyboard-mode="keyboardMode"
      @finished="onFinished"
      @voided="onVoided"
      @quit="phase = 'lobby'"
    />

    <ArenaResults v-else-if="phase === 'results' && summary" :summary="summary" @again="startSprint" @lobby="phase = 'lobby'" />

    <div v-else-if="phase === 'voided'" class="mx-auto flex max-w-xl flex-col items-center gap-4 text-center" data-testid="arena-voided">
      <h1 class="font-display text-2xl font-semibold text-ink">Run voided</h1>
      <p class="text-muted">
        This tab was hidden for {{ (hiddenMs / 1000).toFixed(1) }} s — more than the
        {{ (ARENA_CONFIG.hiddenVoidMs / 1000).toFixed(1) }} s allowed — so the clock can't be trusted and the run was
        discarded. Keep the tab in front while you type.
      </p>
      <div class="flex gap-3">
        <button type="button" class="rounded-md bg-accent px-5 py-2 font-medium text-white hover:bg-accent-strong" data-testid="arena-void-again" @click="startSprint">
          Try again
        </button>
        <button type="button" class="rounded-md border border-line px-4 py-2 text-ink hover:border-accent" data-testid="arena-void-lobby" @click="phase = 'lobby'">
          Back to lobby
        </button>
      </div>
    </div>
  </section>
</template>
