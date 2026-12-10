<script setup lang="ts">
// One card shell, reused by every Settings bucket (Account, Security,
// Notifications, Privacy, Appearance, About) instead of each view
// re-picking its own border/padding/heading classes — same reasoning as
// `.auth-card` in style.css being written once rather than per auth view.
defineProps<{ title: string; description?: string }>();
</script>

<template>
  <section class="rounded-xl border border-line bg-surface p-4 text-sm">
    <h2 class="font-display text-base font-semibold text-ink">{{ title }}</h2>
    <p v-if="description" class="mt-1 text-muted">{{ description }}</p>
    <div class="mt-4 space-y-4">
      <slot />
    </div>
  </section>
</template>
