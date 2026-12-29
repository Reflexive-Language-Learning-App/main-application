<script setup lang="ts">
// Same reasoning as StubToggle.vue, for a dropdown-shaped setting
// (language, time zone, regional format, notification frequency): picking
// a different option never sticks, it just explains why.
import { ref } from "vue";

const props = defineProps<{ id: string; label: string; options: string[]; help?: string }>();
const attempted = ref(false);

function onAttempt(event: Event) {
  (event.target as HTMLSelectElement).value = props.options[0];
  attempted.value = true;
}
</script>

<template>
  <div>
    <label :for="props.id" class="block font-medium text-ink">{{ props.label }}</label>
    <p v-if="props.help" class="mt-1 text-muted">{{ props.help }}</p>
    <select
      :id="props.id"
      class="mt-2 rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-ink"
      :value="props.options[0]"
      @change="onAttempt"
    >
      <option v-for="opt in props.options" :key="opt" :value="opt">{{ opt }}</option>
    </select>
    <p v-if="attempted" role="status" class="mt-2 rounded-md bg-amber-300/10 px-3 py-2 text-amber-200">
      Not built yet — this doesn't change anything, so the selection reverts. Tracked for a future
      stage.
    </p>
  </div>
</template>
