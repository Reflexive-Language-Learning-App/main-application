<script setup lang="ts">
// Settings redesign: one page per bucket (Account & Profile, Security &
// Login, Notifications, Privacy & Data, Appearance & Preferences, About)
// instead of the single flat view this used to be. `router/index.ts`
// redirects bare `/app/settings` to the first bucket, so `{ name:
// "settings" }` links elsewhere in the app (AppLayout's nav, HomeView's
// "Manage account" link) keep working unchanged.
//
// Nav and content live inside ONE bordered panel (a single rounded
// container, divided by one internal border) rather than two separate
// cards with a visible gap and the page background showing through
// between and around them — that two-island look is what actually read
// as "unpolished" here, not the color choice by itself. `AppLayout.vue`'s
// `.app-shell` now carries the night palette all the way down to this
// page's own background, so the panel sits on a surface of the same
// family instead of a flat `bg-paper` field.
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
    <div class="mt-6 flex flex-col overflow-hidden rounded-xl border border-night-line bg-night-surface md:flex-row">
      <nav
        class="shrink-0 border-b border-night-line p-2 text-sm md:w-56 md:border-b-0 md:border-r"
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
      <div class="min-w-0 flex-1 space-y-6 p-4 md:p-6">
        <RouterView />
      </div>
    </div>
  </div>
</template>
