<template>
  <main class="public-page">
    <div class="max-w-2xl">
      <p class="mb-8 flex items-center justify-center gap-2 font-display text-xl font-semibold">
        <img src="/icons/reflexive.svg" width="44" height="44" alt="" /> Reflexive
      </p>
      <h1 class="text-4xl font-semibold tracking-tight sm:text-6xl">
        Learn Spanish words.<br /><span class="text-[#83f0d6]">Recall them faster.</span>
      </h1>
      <p class="mx-auto mt-6 max-w-md leading-relaxed text-[#bec8e5]">
        Pick a topic, type what you remember, and revisit words when they're due for review.
      </p>
      <div class="mt-8 flex flex-wrap justify-center gap-3">
        <RouterLink :to="{ name: 'register' }" class="public-action">Create an account</RouterLink>
        <RouterLink :to="{ name: 'login' }" class="public-action secondary">Log in</RouterLink>
      </div>
    </div>
  </main>
</template>
