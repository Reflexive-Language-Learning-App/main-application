<script setup lang="ts">
// Plain Tailwind, deliberately: `tech_stack.md` §2.1 commits to Tailwind
// only, no component library — vuestic-admin's equivalent layout pulls in
// the whole vuestic-ui kit for this, which would reverse that decision
// rather than speed anything up.
</script>

<template>
  <div class="flex min-h-full items-center justify-center bg-paper px-4 py-12">
    <div class="w-full max-w-sm">
      <RouterLink to="/" class="mb-8 block font-display text-lg font-semibold text-ink">
        Reflexive
      </RouterLink>
      <div class="rounded-xl border border-line bg-surface p-6 shadow-sm">
        <RouterView />
      </div>
    </div>
  </div>
</template>
