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
  await auth.logout();
  await router.push({ name: "login" });
}
</script>

<template>
  <div class="app-shell min-h-full bg-night-surface">
    <header class="border-b border-night-line bg-night-surface-raised">
      <div class="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <RouterLink :to="{ name: 'home' }" class="font-display text-base font-semibold text-paper">
          Reflexive
        </RouterLink>
        <nav class="flex items-center gap-4 text-sm">
          <RouterLink :to="{ name: 'settings' }" class="text-night-muted hover:text-paper">Settings</RouterLink>
          <button type="button" class="text-night-muted hover:text-night-danger" @click="handleLogout">
            Log out
          </button>
        </nav>
      </div>
    </header>
    <main class="mx-auto max-w-5xl px-4 py-10">
      <RouterView />
    </main>
  </div>
</template>
