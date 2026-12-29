<script setup lang="ts">
// The whole signed-in shell — header *and* page body — now carries the
// same "night" surface tokens (style.css's `--color-night-*`, drawn from
// login-logout-background.jpg) as `.auth-card`, via the `.app-shell`
// class below (see style.css for the full scoping rules). Previously
// only the header and the Settings sidebar used these tokens directly,
// so the body dropped back to flat `bg-paper` the moment a view's actual
// content started — the auth screens and the signed-in app read as two
// unrelated products. `max-w-5xl` (was `max-w-4xl`): on a page that's now
// one consistent dark surface rather than a white/beige one, the old
// narrower column read as a small island adrift in empty space even more
// than before.
import { useRouter } from "vue-router";

import { useAuthStore } from "@/store/auth";

const auth = useAuthStore();
const router = useRouter();

async function handleLogout() {
  try { await auth.logout(); }
  finally { await router.replace({ name: "login" }); }
}

function goHome(e: MouseEvent) {
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button !== 0) return;
  const route = router.currentRoute.value;
  if (route.name !== "study") return;
  const back = router.options.history.state.back;
  if (typeof back !== "string") return;
  const parent = router.resolve(back);
  if (parent.name === "home" || parent.name === "study") {
    e.preventDefault();
    router.go(parent.name === "home" ? -1 : -2);
  }
}
</script>

<template>
  <div class="app-shell flex min-h-full flex-col bg-night-surface">
    <header class="border-b border-night-line bg-night-surface-raised">
      <div class="mx-auto flex max-w-5xl items-center justify-between px-4 py-3 pointer-coarse:py-0">
        <RouterLink @click.capture="goHome" :to="{ name: 'home' }" class="flex items-center font-display text-base font-semibold text-paper pointer-coarse:min-h-11">
          Reflexive
        </RouterLink>
        <nav class="flex items-center gap-2 text-sm md:gap-4">
          <RouterLink :to="{ name: 'arena' }" class="flex items-center px-1 text-night-muted hover:text-paper pointer-coarse:min-h-11 pointer-coarse:px-2"
            >Arena</RouterLink
          >
          <RouterLink :to="{ name: 'settings' }" class="flex items-center px-1 text-night-muted hover:text-paper pointer-coarse:min-h-11 pointer-coarse:px-2"
            >Settings</RouterLink
          >
          <button
            type="button"
            class="px-1 text-night-muted hover:text-night-danger pointer-coarse:px-2"
            @click="handleLogout"
          >
            Log out
          </button>
        </nav>
      </div>
    </header>
    <!--
      `flex-1 flex-col`: `.app-shell` only guarantees *itself* is at least
      viewport-tall (`min-h-full`) — a short view (most of them) still just
      sat at the top of that tall box, leaving the rest as bare background
      underneath. Making `main` a column flex item that grows to fill the
      remaining height gives a view's own root element somewhere to grow
      into (`flex-1` on it) *if it wants to* — see SettingsLayout.vue,
      which does. A view that doesn't opt in (HomeView, etc.) is unaffected:
      flex-grow is 0 by default, so it still only takes its content's
      height, same as before.
    -->
    <main class="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 py-6 md:py-10">
      <RouterView />
    </main>
  </div>
</template>
