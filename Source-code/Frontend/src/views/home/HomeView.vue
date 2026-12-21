<script setup lang="ts">
import { useAuthStore } from "@/store/auth";

const auth = useAuthStore();
</script>

<template>
  <div class="rounded-xl border border-line bg-surface p-6">
    <h1 class="font-display text-2xl font-semibold text-ink">
      Welcome{{ auth.email ? `, ${auth.email}` : "" }}
    </h1>
    <p class="mt-2 max-w-md text-sm text-muted">
      Learn new Spanish words and review the ones that are due.
    </p>
    <RouterLink
      :to="{ name: 'settings' }"
      class="mt-6 inline-block rounded-md border border-accent px-4 py-2 text-sm font-medium text-accent hover:bg-accent hover:text-white"
    >
      Manage account
    </RouterLink>
    <RouterLink
      to="/app/study"
      class="ml-3 mt-6 inline-block rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-strong"
    >
      Start studying
    </RouterLink>
  </div>
</template>
