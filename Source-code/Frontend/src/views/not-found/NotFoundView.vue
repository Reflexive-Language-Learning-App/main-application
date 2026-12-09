<script setup lang="ts"></script>

<template>
  <div class="flex min-h-full flex-col items-center justify-center bg-paper px-4 text-center">
    <p class="font-mono text-sm text-muted">404</p>
    <h1 class="mt-2 font-display text-2xl font-semibold text-ink">Page not found</h1>
    <RouterLink :to="{ name: 'intro' }" class="mt-6 text-sm font-medium text-accent hover:text-accent-strong">
      Back to the homepage
    </RouterLink>
  </div>
</template>
