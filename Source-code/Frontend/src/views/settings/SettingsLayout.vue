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
import { nextTick, onMounted, ref, watch } from "vue";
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

async function scrollActiveTabIntoView() {
  await nextTick();
  const container = nav.value;
  const active = container?.querySelector<HTMLElement>("[aria-current='page']");
  if (!container || !active) return;
  // Desktop's vertical list doesn't scroll horizontally, so there's
  // nothing to clamp there — `maxScrollLeft` is 0 and every branch below
  // is a no-op.
  //
  // This used to be `active.scrollIntoView({ inline: "nearest" })`.
  // "nearest" asks the browser to scroll just enough that the element is
  // inside the scrollport, which is a heuristic, not an exact contract:
  // depending on the browser/font metrics that decide the tab's actual
  // pixel width, it can leave the tab's right edge a few px past the
  // strip's own right edge instead of flush with it. Computing
  // `scrollLeft` directly removes that dependency: the tab's right edge
  // in viewport coordinates becomes exactly `container.clientWidth`
  // whenever it's reachable, which is mathematically inside the strip
  // regardless of the tab's width or which browser rendered it.
  const maxScrollLeft = container.scrollWidth - container.clientWidth;
  const targetLeft = active.offsetLeft + active.offsetWidth - container.clientWidth;
  if (active.offsetLeft < container.scrollLeft) {
    container.scrollLeft = active.offsetLeft;
  } else if (targetLeft > container.scrollLeft) {
    container.scrollLeft = Math.min(targetLeft, maxScrollLeft);
  }
}

// A `watch(..., { immediate: true })` callback runs inside `setup()`,
// before this component's own `<template>` is patched into the DOM —
// `nav.value` is still `null` at that point, so the very first call used
// to silently no-op. That's not a theoretical gap: every direct/deep-link
// load (`page.goto("/app/settings/about")`, and every real bookmark or
// page refresh) hits exactly this path, since there's no prior
// client-side route change for a non-immediate watch to react to.
// `onMounted` guarantees the ref is bound, so it owns the first call;
// the watch (now non-immediate) only has to handle later, in-app tab
// switches, where `nav` was already bound by the initial mount.
onMounted(scrollActiveTabIntoView);
watch(() => route.name, scrollActiveTabIntoView);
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
