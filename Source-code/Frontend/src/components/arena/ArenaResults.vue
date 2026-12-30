<script setup lang="ts">
import { computed, ref } from "vue";
import type { Outcome, RunSummary } from "@/lib/arena";

const props = defineProps<{ summary: RunSummary; ranked?: boolean; connected?: boolean }>();
defineEmits<{ again: []; lobby: [] }>();

const pct = (accuracy: number) => `${(accuracy * 100).toFixed(1)}%`;
const labels: Record<Outcome, string> = {
  solved: "Solved", skipped: "Skipped", unfinished: "Time expired · No penalty",
};
const filters = { needs: "Needs Review", solved: "Solved", all: "All Words" };
const selected = ref<keyof typeof filters>("needs");
const groups = computed(() => {
  const all = props.summary.review ?? props.summary.skippedReview.map(word => ({
    word, outcome: "skipped" as const, answer: word.answer,
  }));
  return {
    all,
    needs: all.filter(row => row.outcome !== "solved"),
    solved: all.filter(row => row.outcome === "solved"),
  };
});
</script>

<template>
  <div class="mx-auto w-full max-w-4xl" data-testid="arena-results">
    <header class="text-center">
      <h1 class="ra-label">{{ summary.durationS }}s · {{ !connected ? "Practice" : ranked ? "Ranked" : "Unranked" }}</h1>
      <p class="mt-3 text-sm text-muted">Net score</p>
      <p class="font-display text-6xl font-semibold text-[#b9afff] tabular-nums" data-testid="arena-net-score">{{ summary.netScore }}</p>
    </header>
    <dl class="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div class="py-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Words solved</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-words-solved">{{ summary.wordsSolved }}</dd>
      </div>
      <div class="py-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Typing accuracy</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-accuracy">{{ summary.solvedUnits + summary.deletedUnits ? pct(summary.accuracy) : "—" }}</dd>
      </div>
      <div class="py-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Skips</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-skip-count">{{ summary.skips }}</dd>
      </div>
      <div class="py-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Avg. solve time</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-avg-solve-time">
          {{ summary.avgSolveMs == null ? "—" : (summary.avgSolveMs / 1000).toFixed(1) + "s" }}
        </dd>
      </div>
    </dl>

    <div class="ra-actions my-5">
      <button class="ra-primary" data-testid="arena-again" @click="$emit('again')">Play again</button>
      <button data-testid="arena-back" @click="$emit('lobby')">Back to lobby</button>
    </div>

    <section class="border-t border-line pt-4" data-testid="arena-review">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 class="text-xl font-semibold">Word review</h2>
        <div v-if="summary.review" class="ra-options" role="group" aria-label="Filter words">
          <button v-for="(title, key) in filters" :key="key" :aria-pressed="selected === key"
            :data-testid="`arena-filter-${key}`" @click="selected = key">
            {{ title }} <span class="ml-1 tabular-nums">{{ groups[key].length }}</span>
          </button>
        </div>
        <p v-else class="text-sm text-muted">Only skips were saved for this earlier sprint.</p>
      </div>
      <p v-if="!groups[selected].length" class="py-6 text-center text-muted" role="status" data-testid="arena-review-empty">
        {{ selected === "solved" ? "No words solved." : selected === "all" ? "No words recorded." : "No words to review." }}
      </p>
      <ol v-else :key="selected" tabindex="0" aria-label="Sprint words" class="mt-4 max-h-[45vh] divide-y divide-night-line overflow-y-auto">
        <li v-for="({ word, outcome, answer }, i) in groups[selected]" :key="i"
          class="grid items-center gap-1 py-3 pr-3 [overflow-wrap:anywhere] sm:grid-cols-[1fr_1.3fr_auto] sm:gap-5"
          data-testid="arena-review-item">
          <div>
            <strong class="font-display text-lg" lang="es">{{ answer }}</strong>
            <p v-if="word.accepted_answers.length > 1" class="text-sm text-muted">
              Also accepted <span lang="es">{{ word.accepted_answers.filter(a => a !== answer).join(" / ") }}</span>
            </p>
          </div>
          <div>
            <p>{{ word.prompt }}</p>
            <p class="text-sm text-muted">
              <span v-if="word.pos" class="mr-2 text-[#b9afff]">{{ word.pos }}</span>
              <em v-if="word.context_hint">{{ word.context_hint }}</em>
            </p>
          </div>
          <span class="text-sm sm:w-48 sm:text-right" :class="{
            'text-night-success': outcome === 'solved', 'text-[#ffda93]': outcome === 'unfinished',
            'text-muted': outcome === 'skipped',
          }">{{ labels[outcome] }}</span>
        </li>
      </ol>
    </section>
  </div>
</template>
