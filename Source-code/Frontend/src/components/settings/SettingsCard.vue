<script setup lang="ts">
// One card shell, reused by every Settings bucket (Account, Security,
// Notifications, Privacy, Appearance, About) instead of each view
// re-picking its own heading classes — same reasoning as `.auth-card` in
// style.css being written once rather than per auth view.
//
// No border/rounded/bg-surface here: `SettingsLayout.vue`'s own panel is
// already the one bordered container nav and content live inside (see
// that file's comment on why — "two separate cards with a visible gap...
// that two-island look is what actually read as unpolished"). Giving
// every bucket's content its own full box on top of that nested a card
// inside the panel instead of removing the second card, which produced
// the same unpolished double-box look one level in, plus doubled-up
// padding (this used to add its own `p-4` on top of the panel's own
// `p-4 md:p-6`).
defineProps<{ title: string; description?: string }>();
</script>

<template>
  <section class="text-sm">
    <h2 class="font-display text-base font-semibold text-ink">{{ title }}</h2>
    <p v-if="description" class="mt-1 text-muted">{{ description }}</p>
    <div class="mt-4 space-y-4">
      <slot />
    </div>
  </section>
</template>
