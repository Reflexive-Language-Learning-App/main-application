<script setup lang="ts">
// The sprint screen: countdown, prompt card, timer, banners, keyboard. This is a THIN
// shell over the pure state machine in lib/arena/sprint.ts — it forwards DOM events
// into it and redraws from its snapshot. The interval below only decides WHEN to
// redraw; the time shown always comes from the injected clock's timestamps.
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from "vue";

import { spanishLayout, type ArenaWord, type Layout } from "@/lib/arena";
import { performanceClock, type Clock } from "@/lib/arena/clock";
import { ARENA_CONFIG, type ArenaConfig } from "@/lib/arena/config";
import { isConsumedKey, toKeyInput } from "@/lib/arena/keyboard-event";
import type { KeyboardMode } from "@/lib/arena/keyboard-mode";
import type { Rng } from "@/lib/arena/shuffle";
import { createSprint, type FinishedRun, type SprintSnapshot } from "@/lib/arena/sprint";

import ArenaKeyboard from "./ArenaKeyboard.vue";
import ArenaPromptCard from "./ArenaPromptCard.vue";

const props = defineProps<{
  begin?: () => Promise<number>;
  exhausted?: boolean;
  words: readonly ArenaWord[];
  durationS: number;
  keyboardMode: KeyboardMode;
  // Injection points (tests and later stages); production uses the defaults.
  layout?: Layout;
  clock?: Clock;
  rng?: Rng;
  config?: ArenaConfig;
}>();

const emit = defineEmits<{
  refill: [];
  finished: [run: FinishedRun];
  voided: [info: { hiddenMs: number }];
  quit: [];
}>();

const layout = props.layout ?? spanishLayout;
const config = props.config ?? ARENA_CONFIG;

const sprint = createSprint({
  issued: !!props.begin,
  words: props.words,
  durationS: props.durationS,
  clock: props.clock ?? performanceClock,
  layout,
  config,
  rng: props.rng,
});

const snap = shallowRef<SprintSnapshot>(sprint.snapshot());
const blurred = ref(false);
const glow = ref<string[]>([]);
const shiftHeld = ref(false);

let interval: ReturnType<typeof setInterval> | undefined;
const glowTimers = new Set<ReturnType<typeof setTimeout>>();
let ended = false;
const starting = ref(false);
const empty = ref(false);

const countdownNumber = computed(() => Math.max(1, Math.ceil(snap.value.countdownRemainingMs / 1000)));
const secondsLeft = computed(() => Math.ceil(snap.value.remainingMs / 1000));
const progress = computed(() => (snap.value.durationMs > 0 ? snap.value.remainingMs / snap.value.durationMs : 0));
const pendingGlyph = computed(() => (snap.value.pendingAccent ? layout.accentGlyphs[snap.value.pendingAccent] : null));

function refresh(): void {
  sprint.tick();
  snap.value = sprint.snapshot();
  if (ended) return;
  if (props.begin && sprint.phase === "countdown" && !snap.value.countdownRemainingMs && !starting.value) {
    starting.value = true;
    props.begin().then(ms => {
      if (!ended && ms >= 0) {
        sprint.acknowledge(ms);
        refresh();
      }
    });
  }
  if (props.begin && sprint.phase === "running") {
    empty.value = sprint.remainingWords() === 0;
    if (sprint.remainingWords() <= 15 && !props.exhausted) emit("refill");
  }
  if (sprint.phase === "finished") {
    ended = true;
    stop();
    emit("finished", sprint.run!);
  } else if (sprint.phase === "voided") {
    ended = true;
    stop();
    emit("voided", sprint.voided!);
  } else if (sprint.phase === "quit") {
    ended = true;
    stop();
    emit("quit");
  }
}

function lightKey(code: string): void {
  glow.value = [...glow.value.filter((c) => c !== code), code];
  const timer = setTimeout(() => {
    glowTimers.delete(timer);
    glow.value = glow.value.filter((c) => c !== code);
  }, config.keyGlowMs);
  glowTimers.add(timer);
}

function onKeyDown(e: KeyboardEvent): void {
  if (ended) return;
  shiftHeld.value = e.shiftKey;
  const input = toKeyInput(e);
  if (input === null) return; // Ctrl/Cmd/Alt shortcuts stay with the browser
  const consumed = isConsumedKey(layout, e.code);
  if (consumed) {
    e.preventDefault(); // stop OS accent composition, Firefox Quick Find, focus-moving Tab, scrolling Space
    lightKey(e.code);
  }
  sprint.handleKey(input);
  refresh();
}

function onKeyUp(e: KeyboardEvent): void {
  shiftHeld.value = e.shiftKey;
}
function onVisibility(): void {
  sprint.setHidden(document.visibilityState === "hidden");
  refresh();
}
function onBlur(): void {
  blurred.value = true;
  shiftHeld.value = false;
}
function onFocus(): void {
  blurred.value = false;
}

function stop(): void {
  if (interval !== undefined) clearInterval(interval);
  interval = undefined;
  window.removeEventListener("keydown", onKeyDown);
  window.removeEventListener("keyup", onKeyUp);
  window.removeEventListener("blur", onBlur);
  window.removeEventListener("focus", onFocus);
  document.removeEventListener("visibilitychange", onVisibility);
  for (const timer of glowTimers) clearTimeout(timer);
  glowTimers.clear();
}

onMounted(() => {
  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("keyup", onKeyUp);
  window.addEventListener("blur", onBlur);
  window.addEventListener("focus", onFocus);
  document.addEventListener("visibilitychange", onVisibility);
  if (document.visibilityState === "hidden") sprint.setHidden(true);
  interval = setInterval(refresh, config.uiTickMs);
  refresh();
});

onBeforeUnmount(() => {
  ended = true;
  stop();
});
</script>

<template>
  <div class="relative flex flex-1 flex-col items-center gap-8" data-testid="arena-sprint">
    <!-- Non-blocking banners: typing and the clock carry on underneath both. -->
    <div class="pointer-events-none fixed inset-x-0 top-16 z-10 flex flex-col items-center gap-2 px-4">
      <p
        v-if="blurred"
        class="rounded-md border border-night-danger bg-night-surface-raised px-4 py-2 text-center text-sm text-night-danger"
        role="alert"
        data-testid="arena-focus-lost"
      >
        Keyboard focus lost — click the page to keep typing (the clock is still running)
      </p>
      <p
        v-if="snap.quitBannerVisible"
        class="rounded-md border border-line bg-night-surface-raised px-4 py-2 text-sm text-ink"
        role="status"
        data-testid="arena-quit-banner"
      >
        Press Esc again to quit
      </p>
    </div>

    <template v-if="snap.phase === 'countdown'">
      <div class="flex flex-1 flex-col items-center justify-center gap-3 text-center" data-testid="arena-countdown">
        <p class="text-sm uppercase tracking-widest text-muted">Get ready — keep this tab in front</p>
        <p class="font-display text-8xl font-semibold text-accent tabular-nums" data-testid="arena-countdown-number">{{ starting ? "Connecting…" : countdownNumber }}</p>
      </div>
    </template>

    <template v-else>
      <div class="w-full max-w-2xl">
        <div class="flex items-baseline justify-between text-sm text-muted">
          <span data-testid="arena-solved">Solved {{ snap.wordsSolved }}</span>
          <span class="font-display text-2xl text-ink tabular-nums" data-testid="arena-time">{{ secondsLeft }}s</span>
          <span data-testid="arena-skips">Skips {{ snap.skips }}</span>
        </div>
        <div class="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-night-surface">
          <div class="h-full rounded-full bg-accent" :style="{ width: `${progress * 100}%` }" data-testid="arena-progress" />
        </div>
      </div>
      <div class="flex flex-1 items-center">
        <p v-if="empty" role="status">{{ exhausted ? "All available words completed. Waiting for the timer." : "Reconnecting…" }}</p>
        <ArenaPromptCard v-else :word="snap.word" :buffer="snap.buffer" :pending-glyph="pendingGlyph" />
      </div>
    </template>

    <ArenaKeyboard
      :layout="layout"
      :mode="keyboardMode"
      :glow="glow"
      :pending-accent="snap.pendingAccent"
      :shift="shiftHeld"
    />
    <p class="text-xs text-muted">Tab skips a word · Esc twice quits</p>
  </div>
</template>
