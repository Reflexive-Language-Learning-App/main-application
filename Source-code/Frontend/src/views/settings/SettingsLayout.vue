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
import "../learning.css";
import Icon from "@/components/StudyIcon.vue";
import { nextTick, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

const router = useRouter();
const sections = [
  { name: "settings-account", icon: "family", label: "Account & Profile" },
  { name: "settings-language", icon: "globe", label: "Language" },
  { name: "settings-security", icon: "shield", label: "Security & Login" },
  { name: "settings-notifications", icon: "bell", label: "Notifications" },
  { name: "settings-privacy", icon: "lock", label: "Privacy & Data" },
  { name: "settings-appearance", icon: "sliders", label: "Appearance & Preferences" },
  { name: "settings-about", icon: "info", label: "About" },
].filter(section => router.hasRoute(section.name));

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
  <div class="workspace settings flex min-w-0 flex-col">
    <header class="heading"><div style="margin-left:0"><p class="eyebrow">Preferences</p><h1>Settings</h1></div></header>
    <div
      class="flex flex-col overflow-hidden rounded-xl border border-night-line bg-night-surface md:flex-row"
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
          <Icon :name="section.icon"/>{{ section.label }}
        </RouterLink>
      </nav>
      <div class="min-w-0 flex-1 space-y-6 p-4 md:p-6">
        <RouterView />
      </div>
    </div>
  </div>
</template>

<style scoped>
.settings{color-scheme:dark;overflow-wrap:anywhere}
.settings nav{background:#191f3b}
.settings nav a{gap:12px;padding:15px;font-size:15px;color:#bbc4e2;margin-bottom:5px}
.settings nav a[aria-current]{background:#3a366c;color:#eeeaff}
.settings nav svg{flex-shrink:0}
.settings :deep(h2){font-size:23px;line-height:1.4;margin-bottom:14px}
.settings :deep(section + section){padding-top:26px;border-top:1px solid #354064}
.settings :deep(section){font-size:15px;line-height:1.55}
.settings :deep(section > div > div){padding-block:9px}
.settings :deep(select){background:#252e53;color:#e0e4ff;min-width:170px;padding:9px 12px}
.settings :deep(.text-muted){color:#b0bbdc}
.settings :deep(.border-accent){border-color:#716ab8}
.settings :deep(.text-accent){color:#bab3ff}
@media(min-width:900px){
.settings{max-width:1160px;margin-inline:auto}
.settings nav{width:308px;padding:20px}
.settings nav+div{background:#1d2444;padding:38px 46px;min-height:550px}
}
</style>
