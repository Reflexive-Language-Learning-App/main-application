<script setup lang="ts">
// The header deliberately uses the same "night" surface tokens
// (style.css's `--color-night-*`, drawn from login-logout-background.jpg)
// as `.auth-card` / `SettingsLayout.vue`'s sidebar, rather than the flat
// `bg-surface` white it used to — before this, the signed-out auth
// screens and the signed-in app shell shared no visual language at all.
// The page body below the header stays on the light `bg-paper` surface;
// only the persistent chrome (header, and the settings sidebar) carries
// the night palette, the same split `AuthLayout.vue` draws between its
// photo backdrop and the task content inside `.auth-card`.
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
  <div class="min-h-full bg-paper">
    <header class="border-b border-night-line bg-night-surface">
      <div class="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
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
    <main class="mx-auto max-w-4xl px-4 py-10">
      <RouterView />
    </main>
  </div>
</template>
