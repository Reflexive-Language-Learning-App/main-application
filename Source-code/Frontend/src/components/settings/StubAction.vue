<script setup lang="ts">
// Same reasoning as StubToggle.vue, for a button-shaped action (e.g.
// "Download my data") rather than a checkbox: clicking it never performs
// anything real, it just says so.
import { ref } from "vue";

const props = defineProps<{ label: string; help?: string }>();
const attempted = ref(false);
</script>

<template>
  <div>
    <button
      type="button"
      class="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink hover:border-accent"
      @click="attempted = true"
    >
      {{ props.label }}
    </button>
    <p v-if="props.help" class="mt-1 text-muted">{{ props.help }}</p>
    <p v-if="attempted" role="status" class="mt-2 rounded-md bg-amber-300/10 px-3 py-2 text-amber-200">
      Not built yet — nothing happened. Tracked for a future stage.
    </p>
  </div>
</template>
