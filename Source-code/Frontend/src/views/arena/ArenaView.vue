<script setup lang="ts">
import { useKeyboardMode } from "@/composables/arena/useKeyboardMode";
import { useSprintSession } from "@/composables/arena/useSprintSession";
import { ARENA_CONFIG, esWords } from "@/lib/arena";
import ArenaDrill from "@/components/arena/ArenaDrill.vue";
import ArenaLobby from "@/components/arena/ArenaLobby.vue";
import ArenaResults from "@/components/arena/ArenaResults.vue";
import ArenaSprint from "@/components/arena/ArenaSprint.vue";

const props = defineProps<{ connected?: boolean }>();
const keyboardMode = useKeyboardMode();
const {
  phase, durationS, summary, hiddenMs, sprintKey, ranked, words, exhausted,
  message, discrepancy, login, lobby, startSprint, begin, refill, onFinished, onVoided, retryAction,
} = useSprintSession(!!props.connected);
</script>

<template>
  <section class="flex flex-1 flex-col">
    <p v-if="discrepancy" role="status">The server adjusted your result after checking your answers.</p>
    <div v-if="phase === 'busy' || phase === 'error'" class="m-auto space-y-4 text-center" role="status">
      <p>{{ message }}</p>
      <div v-if="phase === 'error'" class="flex justify-center gap-4">
        <a v-if="login" href="/auth/login">Sign in</a>
        <button v-else class="text-accent" @click="retryAction()">Try again</button>
        <button @click="lobby">Back to lobby</button>
      </div>
    </div>
    <ArenaLobby
      :connected="connected"
      v-model:ranked="ranked"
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
      :words="connected ? words : esWords"
      :begin="connected ? begin : undefined"
      :exhausted="exhausted"
      @refill="refill"
      :duration-s="durationS"
      :keyboard-mode="keyboardMode"
      @finished="onFinished"
      @voided="onVoided"
      @quit="lobby"
    />

    <ArenaResults v-else-if="phase === 'results' && summary" :ranked="ranked" :summary="summary" @again="startSprint" @lobby="lobby" />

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
