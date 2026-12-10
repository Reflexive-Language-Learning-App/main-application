<script setup lang="ts">
// Settings redesign: one page per bucket (Account & Profile, Security &
// Login, Notifications, Privacy & Data, Appearance & Preferences, About)
// instead of the single flat view this used to be. `router/index.ts`
// redirects bare `/app/settings` to the first bucket, so `{ name:
// "settings" }` links elsewhere in the app (AppLayout's nav, HomeView's
// "Manage account" link) keep working unchanged.
//
// The dark "night" nav here deliberately echoes `.auth-card`'s palette
// (style.css) rather than introducing a third color scheme — see
// `AppLayout.vue`'s header for the same reasoning. Before this, the
// signed-out auth screens and the signed-in app shell shared no visual
// language at all.
const sections = [
  { name: "settings-account", label: "Account & Profile" },
  { name: "settings-security", label: "Security & Login" },
  { name: "settings-notifications", label: "Notifications" },
  { name: "settings-privacy", label: "Privacy & Data" },
  { name: "settings-appearance", label: "Appearance & Preferences" },
  { name: "settings-about", label: "About" },
];
</script>

<template>
  <div>
    <h1 class="font-display text-2xl font-semibold text-ink">Settings</h1>
    <div class="mt-6 flex flex-col gap-6 md:flex-row">
      <nav
        class="shrink-0 rounded-xl border border-night-line bg-night-surface p-2 text-sm md:w-56"
        aria-label="Settings sections"
      >
        <RouterLink
          v-for="section in sections"
          :key="section.name"
          :to="{ name: section.name }"
          class="block rounded-md px-3 py-2 font-medium text-night-muted hover:bg-night-surface-raised hover:text-paper"
          active-class="bg-night-surface-raised text-paper"
        >
          {{ section.label }}
        </RouterLink>
      </nav>
      <div class="min-w-0 flex-1 space-y-6">
        <RouterView />
      </div>
    </div>
  </div>
</template>
