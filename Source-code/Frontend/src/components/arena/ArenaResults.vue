<script setup lang="ts">
// Results: Net Score, words solved, accuracy, skips, sec/word, and the skipped-word
// review with each word's full disambiguated form (proposal §3.3).
import type { RunSummary } from "@/lib/arena/results";

defineProps<{ summary: RunSummary; ranked?: boolean }>();
defineEmits<{ again: []; lobby: [] }>();

const pct = (accuracy: number) => `${(accuracy * 100).toFixed(1)}%`;
</script>

<template>
  <div class="mx-auto flex w-full max-w-3xl flex-col gap-6" data-testid="arena-results">
    <header class="text-center">
      <p class="text-xs uppercase tracking-widest text-muted">Net Score</p>
      <p class="font-display text-7xl font-semibold text-accent tabular-nums" data-testid="arena-net-score">{{ summary.netScore }}</p>
      <p class="mt-1 text-sm text-muted">{{ summary.durationS }}s sprint · {{ ranked ? "Ranked" : "Unranked Timed" }}</p>
    </header>

    <dl class="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div class="rounded-lg border border-line bg-surface p-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Words solved</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-words-solved">{{ summary.wordsSolved }}</dd>
      </div>
      <div class="rounded-lg border border-line bg-surface p-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Accuracy</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-accuracy">{{ pct(summary.accuracy) }}</dd>
      </div>
      <div class="rounded-lg border border-line bg-surface p-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Skips</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-skip-count">{{ summary.skips }}</dd>
      </div>
      <div class="rounded-lg border border-line bg-surface p-3 text-center">
        <dt class="text-xs uppercase tracking-widest text-muted">Sec / word</dt>
        <dd class="font-display text-2xl text-ink" data-testid="arena-sec-per-word">{{ summary.secPerWord === null ? "—" : summary.secPerWord.toFixed(1) }}</dd>
      </div>
    </dl>

    <section class="rounded-lg border border-line bg-surface p-4" data-testid="arena-review">
      <h2 class="font-display text-lg text-ink">Skipped words</h2>
      <p v-if="summary.skippedReview.length === 0" class="mt-2 text-sm text-muted" data-testid="arena-review-empty">
        You skipped nothing — no words to review.
      </p>
      <ul v-else class="mt-3 flex flex-col divide-y divide-night-line">
        <li v-for="(word, i) in summary.skippedReview" :key="`${word.id}-${i}`" class="flex flex-wrap items-center justify-between gap-3 py-3" data-testid="arena-review-item">
          <div>
            <p class="text-ink">
              <span class="font-mono text-lg">{{ word.answer }}</span>
              <span class="text-muted"> — {{ word.prompt }}</span>
              <span v-if="word.context_hint" class="text-muted"> ({{ word.context_hint }})</span>
              <span v-if="word.pos" class="ml-1 text-xs text-muted">[{{ word.pos }}]</span>
            </p>
            <p v-if="word.accepted_answers.length > 1" class="text-xs text-muted">
              Also accepted: {{ word.accepted_answers.filter((a) => a !== word.answer).join(", ") }}
            </p>
          </div>
          <button
            type="button"
            disabled
            title="Available once Track A exposes study decks"
            class="cursor-not-allowed rounded-md border border-line px-3 py-1 text-xs text-muted opacity-60"
            data-testid="arena-add-to-deck"
          >
            Add to Track A Study Deck
          </button>
        </li>
      </ul>
    </section>

    <div class="flex flex-wrap justify-center gap-3">
      <button type="button" class="rounded-md bg-accent px-5 py-2 font-medium text-white hover:bg-accent-strong" data-testid="arena-again" @click="$emit('again')">
        Play again
      </button>
      <button type="button" class="rounded-md border border-line px-4 py-2 text-ink hover:border-accent" data-testid="arena-back" @click="$emit('lobby')">
        Back to lobby
      </button>
    </div>
  </div>
</template>
