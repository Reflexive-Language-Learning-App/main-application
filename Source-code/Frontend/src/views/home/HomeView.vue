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
      Immersion and Reflex Arena land here as their own Implementation stages ship — see
      <code class="font-mono text-xs">Documentation/Foundational/architecture.md</code>.
    </p>
    <RouterLink
      :to="{ name: 'settings' }"
      class="mt-6 inline-block rounded-md border border-accent px-4 py-2 text-sm font-medium text-accent hover:bg-accent hover:text-white"
    >
      Manage account
    </RouterLink>
  </div>
</template>
