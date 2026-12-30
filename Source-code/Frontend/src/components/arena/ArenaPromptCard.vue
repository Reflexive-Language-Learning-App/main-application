<script setup lang="ts">
// Prompt card (proposal §3.3): the English gloss, large and centred, with small muted
// pills underneath that exist ONLY when the word has a `pos` / `context_hint`.
import { type ArenaWord } from "@/lib/arena";

defineProps<{
  word: ArenaWord;
  /** What has been typed so far. */
  buffer: string;
  /** The accent glyph (´ ¨) waiting for a vowel, if any. */
  pendingGlyph: string | null;
}>();
</script>

<template>
  <div class="flex w-full flex-col items-center gap-3 [overflow-wrap:anywhere] text-center" data-testid="arena-prompt-card">
    <p class="font-display text-balance text-4xl font-semibold tracking-tight text-ink md:text-6xl" data-testid="arena-prompt">{{ word.prompt }}</p>
    <div class="flex min-h-7 flex-wrap justify-center gap-2 text-xs text-muted">
      <span v-if="word.pos" class="rounded-full bg-[#332e59] px-3 py-1 text-[#cec5ff]" data-testid="arena-pill-pos">[{{ word.pos }}]</span>
      <span v-if="word.context_hint" class="text-sm italic" data-testid="arena-pill-hint">{{ word.context_hint }}</span>
    </div>
    <p class="mt-2 min-h-14 w-full max-w-lg border-b border-line font-mono text-3xl text-[#cec5ff] md:text-4xl" aria-live="off" data-testid="arena-buffer">
      <span>{{ buffer }}</span><span v-if="pendingGlyph" class="text-[#ffda93]" data-testid="arena-pending">{{ pendingGlyph }}</span
      ><span class="ml-0.5 inline-block w-0.5 motion-safe:animate-pulse bg-[#b9afff] align-middle" style="height: 1em" />
    </p>
  </div>
</template>
