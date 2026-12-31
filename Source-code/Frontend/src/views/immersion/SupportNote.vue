<script setup lang="ts">
import type { Note } from "@/lib/api/sentences";
defineProps<{ language?: string; note: Note; busy: boolean }>();
defineEmits<{ prepare: [] }>();
</script>

<template>
  <p class="my-3">
    This exercise uses <strong :lang="language">{{ note.term }}</strong> ({{ note.meaning }}).
    {{ note.due ? "It’s due for review." : "You haven’t studied it yet." }}
  </p>
  <p class="mb-4">{{ note.topic }} · {{ note.completed }} of {{ note.total }} studied
    ({{ Math.round(100 * note.completed / note.total) }}%)</p>
  <button class="inline-flex items-center gap-2 rounded-xl bg-yellow-300 px-5 py-3 font-semibold text-slate-950"
    :disabled="busy" @click="$emit('prepare')">
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" aria-hidden="true">
      <path d="M10 5Q6 2 1 4v12q5-2 9 1 4-3 9-1V4q-5-2-9 1v12" />
    </svg>
    {{ note.due ? "Review" : "Learn now" }}
  </button>
</template>
