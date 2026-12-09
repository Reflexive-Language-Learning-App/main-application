<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";

// `ForgotPasswordView` always lands here, whether or not the address has an
// account (password-reset.md §3 — no account enumeration), so the copy is
// deliberately conditional ("if an account exists"), never a confirmation.
const route = useRoute();
const isPasswordReset = computed(() => route.query.context === "password-reset");
</script>

<template>
  <div class="text-center">
    <h1 class="font-display text-xl font-semibold text-ink">Check your email</h1>
    <p v-if="isPasswordReset" class="mt-3 text-sm text-muted">
      If an account exists for that address, we've sent a link to reset your password.
    </p>
    <p v-else class="mt-3 text-sm text-muted">We've sent you a link. Open it to continue.</p>
    <RouterLink
      :to="{ name: 'login' }"
      class="mt-6 inline-block text-sm font-medium text-accent hover:text-accent-strong"
    >
      Back to login
    </RouterLink>
  </div>
</template>
