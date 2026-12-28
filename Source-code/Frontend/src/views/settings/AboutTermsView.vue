<script setup lang="ts">
import StubPageNotice from "@/components/settings/StubPageNotice.vue";
</script>

<template>
  <!-- No own border/bg/padding — see SettingsCard.vue's comment. -->
  <section class="text-sm">
    <h2 class="font-display text-base font-semibold text-ink">Terms & Conditions</h2>
    <StubPageNotice class="mt-3" />
    <RouterLink :to="{ name: 'settings-about' }" class="mt-5 inline-block text-accent hover:underline">Back to About</RouterLink>
  </section>
</template>
