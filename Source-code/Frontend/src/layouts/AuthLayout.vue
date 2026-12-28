<script setup lang="ts">
// Plain Tailwind, deliberately: `tech_stack.md` §2.1 commits to Tailwind
// only, no component library — vuestic-admin's equivalent layout pulls in
// the whole vuestic-ui kit for this, which would reverse that decision
// rather than speed anything up.
//
// `.auth-backdrop` (style.css) replaces the old flat `bg-paper` fill with
// the login/register/reset photo backdrop — one class, applied once here,
// not reimplemented per view.
//
// `.auth-card` replaces the flat white `bg-surface` panel with a solid,
// opaque "night surface" drawn from the photo's own palette (style.css)
// — not a translucent/blurred panel over the image.
</script>

<template>
  <div class="auth-backdrop flex min-h-full items-center justify-center px-4 py-12">
    <div class="w-full max-w-sm">
      <RouterLink to="/" class="mb-5 flex items-center gap-2 font-display text-lg font-semibold text-white">
        <img src="/icons/reflexive.svg" width="40" height="40" alt="" /> Reflexive
      </RouterLink>
      <div class="auth-card rounded-xl border p-6 shadow-xl">
        <RouterView />
      </div>
    </div>
  </div>
</template>
