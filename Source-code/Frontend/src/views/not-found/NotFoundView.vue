<template>
  <main class="public-page">
    <div class="max-w-lg">
      <img class="mx-auto mb-6" src="/icons/reflexive.svg" width="64" height="64" alt="Reflexive" />
      <p class="font-mono text-sm tracking-widest text-[#83f0d6]">404</p>
      <h1 class="mt-3 text-4xl font-semibold tracking-tight">Page not found</h1>
      <p class="mt-4 text-[#bec8e5]">This link may be out of date. Check the address or start again from home.</p>
      <RouterLink :to="{ name: 'intro' }" class="public-action mt-8">Back to the homepage</RouterLink>
    </div>
  </main>
</template>
