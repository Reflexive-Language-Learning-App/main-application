<script setup lang="ts">
// Nothing here is real either: there's one fixed theme (style.css's
// tokens), no i18n, and no locale/timezone formatting anywhere in the app.
//
// Theme used to be a `StubToggle` labeled "Dark mode" that always
// rendered unchecked — which actively lied: the app's one fixed theme
// *is* a dark theme (`.app-shell`'s night-surface tokens), so showing
// that toggle permanently off told the user the opposite of what they
// were looking at. A `StubSelect` fits what's actually true: there are
// three themes a user would expect to choose between, exactly one of
// which is implemented, so `options[0]` ("Dark") is both the real
// current theme and the only one that doesn't trigger the stub notice —
// picking "Light" or "System" reverts and explains why, the same as
// every other control on this page.
import SettingsCard from "@/components/settings/SettingsCard.vue";
import StubSelect from "@/components/settings/StubSelect.vue";
</script>

<template>
  <SettingsCard
    title="Appearance & Preferences"
    description="The app currently ships one fixed theme and one locale — nothing on this page is wired up."
  >
    <StubSelect
      id="theme"
      label="Theme"
      help="This app only has a dark theme today — there's no light or system option yet."
      :options="['Dark', 'Light', 'System']"
    />
    <StubSelect id="language" label="Language" :options="['English']" />
    <StubSelect id="timezone" label="Time zone" :options="['Browser default']" />
    <StubSelect id="regional-format" label="Date & number format" :options="['Browser default']" />
  </SettingsCard>
</template>
