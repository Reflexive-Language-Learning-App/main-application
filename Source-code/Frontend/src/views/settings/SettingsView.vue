<script setup lang="ts">
import { useAuthStore } from "@/store/auth";

const auth = useAuthStore();
</script>

<template>
  <div>
    <h1 class="font-display text-2xl font-semibold text-ink">Settings</h1>
    <dl class="mt-6 max-w-md rounded-xl border border-line bg-surface p-4 text-sm">
      <dt class="text-muted">Email</dt>
      <dd class="mt-1 font-medium text-ink">{{ auth.email }}</dd>
    </dl>
    <!--
      Update / deactivate land with Stage 6 (`/api/identity/users/me`, "queued").
      Deliberately no inert buttons until there is an endpoint behind them.
    -->
    <p class="mt-4 max-w-md text-sm text-muted">
      Changing your email or password, and deleting your account, arrive with the next identity stage.
    </p>
  </div>
</template>
