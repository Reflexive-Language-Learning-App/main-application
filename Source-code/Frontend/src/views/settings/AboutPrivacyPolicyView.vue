<script setup lang="ts">
import StubPageNotice from "@/components/settings/StubPageNotice.vue";
</script>

<template>
  <!-- No own border/bg/padding — see SettingsCard.vue's comment. -->
  <section class="text-sm">
    <h2 class="font-display text-base font-semibold text-ink">Privacy Policy</h2>
    <StubPageNotice class="mt-3" />
    <p class="mt-4 text-muted">
      [ Placeholder. Describe what data this app actually collects (per Stage 1–6: email,
      hashed password, session tokens — see `Documentation/Implementation/Identity & Auth —
      Initial Implementation on fastapi-users.md`), why, how long it's kept, and how a user can
      see or remove it — once Privacy & Data's export/visibility features above are real, this
      text needs to describe them accurately rather than aspirationally. ]
    </p>
  </section>
</template>
