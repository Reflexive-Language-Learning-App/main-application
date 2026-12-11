<script setup lang="ts">
import StubPageNotice from "@/components/settings/StubPageNotice.vue";
</script>

<template>
  <!-- No own border/bg/padding — see SettingsCard.vue's comment. -->
  <section class="text-sm">
    <h2 class="font-display text-base font-semibold text-ink">Terms & Conditions</h2>
    <StubPageNotice class="mt-3" />
    <p class="mt-4 text-muted">
      [ Placeholder. Needs the usual sections (acceptable use, account termination — note Privacy
      & Data's "Deactivate account" is a real feature already, so this text should describe what
      deactivation actually does rather than a generic clause, liability, governing law) before
      this app is shown to anyone outside the dev console. ]
    </p>
  </section>
</template>
