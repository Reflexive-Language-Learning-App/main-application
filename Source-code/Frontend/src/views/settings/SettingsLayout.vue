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
import { nextTick, ref, watch } from "vue";
import { useRoute } from "vue-router";

const sections = [
  { name: "settings-account", label: "Account & Profile" },
  { name: "settings-security", label: "Security & Login" },
  { name: "settings-notifications", label: "Notifications" },
  { name: "settings-privacy", label: "Privacy & Data" },
  { name: "settings-appearance", label: "Appearance & Preferences" },
  { name: "settings-about", label: "About" },
];

// Below `md` the nav is a single-row, horizontally scrolling tab strip
// instead of a six-row stacked list: stacked, it took ~230px — over half
// of a phone's first screen — before any setting was visible. Keep the
// active tab in view, since a strip hides whatever doesn't fit.
const nav = ref<HTMLElement | null>(null);
const route = useRoute();
watch(
  () => route.name,
  async () => {
    await nextTick();
    const active = nav.value?.querySelector<HTMLElement>("[aria-current='page']");
    // `inline: "nearest"` is a no-op on desktop's vertical list.
    active?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  },
  { immediate: true },
);
</script>

<template>
  <div class="flex min-w-0 flex-1 flex-col">
    <h1 class="font-display text-2xl font-semibold text-ink">Settings</h1>
    <!--
      `flex-1`: without it this panel only ever sized to its own content
      (see AppLayout.vue's `main` comment) and just floated near the top
      of the page on any view taller than that, with bare background
      underneath — the dead space the screenshot showed. With it, the
      panel grows to fill whatever height `main` has going — on desktop
      that stretches the nav column and the divider down with it (flex's
      default `align-items: stretch`, not anything explicit here); on
      mobile (`flex-col`) it just gives the stacked content a floor to
      grow to instead of stopping dead. A page with more content than
      that floor still simply grows taller and the page scrolls, exactly
      as before — this only fills in the *extra* space, never clips.
    -->
    <div
      class="mt-4 flex flex-1 flex-col overflow-hidden md:mt-6 rounded-xl border border-night-line bg-night-surface md:flex-row"
    >
      <nav
        ref="nav"
        class="flex shrink-0 gap-1 overflow-x-auto overscroll-x-contain border-b border-night-line p-2 text-sm [scrollbar-width:none] md:block md:w-56 md:overflow-visible md:border-b-0 md:border-r"
        aria-label="Settings sections"
      >
        <RouterLink
          v-for="section in sections"
          :key="section.name"
          :to="{ name: section.name }"
          class="flex shrink-0 items-center whitespace-nowrap rounded-md px-3 py-2 font-medium pointer-coarse:min-h-11 md:whitespace-normal text-night-muted hover:bg-night-surface-raised hover:text-paper"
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
