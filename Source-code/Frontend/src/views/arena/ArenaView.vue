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
  <section class="ra flex min-w-0 flex-1 flex-col">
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

    <ArenaResults v-else-if="phase === 'results' && summary" :connected="connected" :ranked="ranked" :summary="summary" @again="startSprint" @lobby="lobby" />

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

<style>
.ra { --lavender: #b9afff; color: #f4f5ff; }
.ra :focus-visible, .ra input:focus-visible + span {
  outline: 2px solid var(--lavender);
  outline-offset: 3px;
}
.ra .ra-label, .ra legend {
  color: var(--lavender);
  font: 600 .75rem/1.5 var(--font-body);
  letter-spacing: .12em;
  text-transform: uppercase;
  margin-inline: auto;
}
.ra-strip, .ra-actions, .ra-options {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: .75rem;
}
.ra-strip {
  padding: 1.2rem .75rem;
  gap: 1.2rem 2rem;
  background: #1d2444;
  border: 1px solid #343e65;
  border-radius: 1rem;
}
.ra-options { gap: .25rem; margin-top: .45rem; }
.ra-options label { position: relative; }
.ra-options input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; }
.ra-options label > span, .ra-options button, .ra-actions button {
  display: block;
  padding: .6rem .75rem;
  border-radius: .55rem;
  font-size: .92rem;
  font-weight: 550;
  color: #c4cbea;
  cursor: pointer;
}
.ra-actions button { border: 1px solid #46527f; padding: .75rem 1.45rem; }
.ra-options input:checked + span, .ra-options button[aria-pressed=true] {
  background: #40386e;
  box-shadow: inset 0 0 0 1px #a99af8;
  color: #f4efff;
}
.ra-options input:disabled { cursor: not-allowed; }
.ra-options input:disabled + span { opacity: .52; text-decoration: line-through; }
.ra-options input:enabled:hover + span, .ra-options button:hover, .ra-actions button:hover {
  background-color: #37436c;
  color: white;
}
.ra-actions .ra-primary { background: var(--lavender); color: #171735; border-color: transparent; }
.ra-actions .ra-primary:hover { background: #d1c9ff; color: #171735; }
.ra kbd { border: 1px solid #47547a; padding: .1rem .32rem; border-radius: .3rem; color: #e5e6ff; }
@media (max-width: 480px) {
  .ra-options label > span, .ra-options button { padding: .65rem .45rem; font-size: .83rem; }
}
</style>
