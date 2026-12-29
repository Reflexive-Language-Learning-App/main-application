<script setup lang="ts">
/**
 * A toggle for a setting named in the redesign's bucket list that has no
 * implementation behind it yet (no column, no route, no stored
 * preference — see each view's own comments for which).
 *
 * Deliberately NOT a real checkbox the user can turn on: flipping it
 * would persist nothing, survive no reload, and do nothing on the
 * backend, which is a worse outcome than not having the control at all
 * (a toggle that silently does nothing teaches the user to stop trusting
 * every other toggle on the page). So this always renders unchecked and,
 * on any attempt to flip it, snaps back and shows why instead.
 */
import { ref } from "vue";

const props = defineProps<{ id: string; label: string; help?: string }>();
const attempted = ref(false);

function onAttempt(event: Event) {
  (event.target as HTMLInputElement).checked = false;
  attempted.value = true;
}
</script>

<template>
  <div>
    <label class="flex items-start gap-3 pointer-coarse:min-h-11 pointer-coarse:py-1">
      <input :id="props.id" type="checkbox" class="mt-1" :checked="false" @change="onAttempt" />
      <span>
        <span class="font-medium text-ink">{{ props.label }}</span>
        <span v-if="props.help" class="mt-1 block text-muted">{{ props.help }}</span>
      </span>
    </label>
    <p v-if="attempted" role="status" class="mt-2 rounded-md bg-amber-300/10 px-3 py-2 text-amber-200">
      Not built yet — this setting doesn't do anything yet, so turning it on wouldn't actually
      change anything. Tracked for a future stage.
    </p>
  </div>
</template>
