<script setup lang="ts"></script>

<template>
  <div class="flex min-h-full flex-col items-center justify-center bg-ink px-4 py-20 text-center">
    <p class="font-mono text-sm tracking-tight text-accent">速 速く はやく</p>
    <h1 class="mt-4 max-w-xl font-display text-4xl font-semibold text-paper sm:text-5xl">
      Train your reflexes in every script you're learning.
    </h1>
    <p class="mt-4 max-w-md text-base text-paper/70">
      Short, fast drills across Japanese, Korean, Tamil, Hindi, Arabic and more — typed, not
      multiple-choice.
    </p>
    <div class="mt-8 flex gap-3">
      <RouterLink
        :to="{ name: 'register' }"
        class="rounded-md bg-accent px-5 py-2.5 text-sm font-semibold text-white hover:bg-accent-strong"
      >
        Create an account
      </RouterLink>
      <RouterLink
        :to="{ name: 'login' }"
        class="rounded-md border border-paper/30 px-5 py-2.5 text-sm font-semibold text-paper hover:border-paper/60"
      >
        Log in
      </RouterLink>
    </div>
  </div>
</template>
