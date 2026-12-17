<script setup lang="ts">
// Prompt card (proposal §3.3): the English gloss, large and centred, with small muted
// pills underneath that exist ONLY when the word has a `pos` / `context_hint`.
import type { ArenaWord } from "@/lib/arena";

defineProps<{
  word: ArenaWord;
  /** What has been typed so far. */
  buffer: string;
  /** The accent glyph (´ ¨) waiting for a vowel, if any. */
  pendingGlyph: string | null;
}>();
</script>

<template>
  <div class="flex flex-col items-center gap-3 text-center" data-testid="arena-prompt-card">
    <p class="font-display text-5xl font-semibold text-ink md:text-6xl" data-testid="arena-prompt">{{ word.prompt }}</p>
    <div v-if="word.pos || word.context_hint" class="flex flex-wrap justify-center gap-2 text-xs text-muted">
      <span v-if="word.pos" class="rounded-full border border-line px-2 py-0.5" data-testid="arena-pill-pos">[{{ word.pos }}]</span>
      <span v-if="word.context_hint" class="rounded-full border border-line px-2 py-0.5" data-testid="arena-pill-hint">{{ word.context_hint }}</span>
    </div>
    <p class="mt-2 min-h-12 font-mono text-4xl text-ink" aria-live="off" data-testid="arena-buffer">
      <span>{{ buffer }}</span><span v-if="pendingGlyph" class="text-accent" data-testid="arena-pending">{{ pendingGlyph }}</span
      ><span class="ml-0.5 inline-block w-0.5 animate-pulse bg-accent align-middle" style="height: 1em" />
    </p>
  </div>
</template>
