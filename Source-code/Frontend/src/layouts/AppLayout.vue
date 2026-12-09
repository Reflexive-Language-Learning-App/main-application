<script setup lang="ts">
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
    <header class="border-b border-line bg-surface">
      <div class="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
        <RouterLink :to="{ name: 'home' }" class="font-display text-base font-semibold text-ink">
          Reflexive
        </RouterLink>
        <nav class="flex items-center gap-4 text-sm">
          <RouterLink :to="{ name: 'settings' }" class="text-muted hover:text-ink">Settings</RouterLink>
          <button type="button" class="text-muted hover:text-danger" @click="handleLogout">Log out</button>
        </nav>
      </div>
    </header>
    <main class="mx-auto max-w-4xl px-4 py-10">
      <RouterView />
    </main>
  </div>
</template>
