<script setup lang="ts">
// Nothing here is real either: there's one fixed theme (style.css's
// tokens), no i18n, and no locale/timezone formatting anywhere in the app.
import SettingsCard from "@/components/settings/SettingsCard.vue";
import StubSelect from "@/components/settings/StubSelect.vue";
import StubToggle from "@/components/settings/StubToggle.vue";
</script>

<template>
  <SettingsCard
    title="Appearance & Preferences"
    description="The app currently ships one fixed theme and one locale — nothing on this page is wired up."
  >
    <StubToggle id="dark-mode" label="Dark mode" />
    <StubSelect id="language" label="Language" :options="['English']" />
    <StubSelect id="timezone" label="Time zone" :options="['Browser default']" />
    <StubSelect id="regional-format" label="Date & number format" :options="['Browser default']" />
  </SettingsCard>
</template>
