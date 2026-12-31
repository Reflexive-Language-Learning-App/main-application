<script setup lang="ts">
import { libraryView, views } from "@/lib/immersion/preferences";
import StubSelect from "@/components/settings/StubSelect.vue";
import SettingsCard from "@/components/settings/SettingsCard.vue";
</script>

<template>
  <SettingsCard title="Appearance & Preferences" description="Study preferences are saved in this browser.">
    <label
      >Topic library view<select v-model="libraryView">
        <option v-for="v in views" :key="v">{{ v }}</option>
      </select></label
    >
  </SettingsCard>
  <SettingsCard title="Display and region" description="These defaults are fixed in this version.">
    <StubSelect id="theme" label="Theme" :options="['Dark', 'Light', 'System']" />
    <dl>
      <div
        v-for="(value, name) in {
          'Interface language': 'English',
          'Time zone': 'Browser default',
          'Date & number format': 'Browser default',
        }"
        :key="name"
      >
        <dt>{{ name }}</dt>
        <dd class="text-muted">{{ value }}</dd>
      </div>
    </dl>
  </SettingsCard>
</template>

<style scoped>
label,
:deep(div:has(> #theme)),
dl div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}
dl div {
  padding: 12px 0;
}
</style>
