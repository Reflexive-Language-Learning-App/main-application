<script setup lang="ts">
// Nothing here is real: there's no email/push/in-app notification system
// anywhere in the Implementation doc's stage table, so every control on
// this page is a `StubToggle`/`StubSelect`.
import StubSelect from "@/components/settings/StubSelect.vue";
import StubToggle from "@/components/settings/StubToggle.vue";
import SettingsCard from "@/components/settings/SettingsCard.vue";
</script>

<template>
  <SettingsCard
    title="Notifications"
    description="No notification system exists yet (email, push, or otherwise) — nothing on this page is wired up."
  >
    <StubToggle id="notify-email" label="Email notifications" />
    <StubToggle id="notify-push" label="Push notifications" />
    <StubToggle id="notify-in-app" label="In-app alerts" />
    <StubSelect
      id="notify-frequency"
      label="Frequency"
      :options="['Immediately', 'Daily digest', 'Weekly digest']"
    />
  </SettingsCard>
</template>
