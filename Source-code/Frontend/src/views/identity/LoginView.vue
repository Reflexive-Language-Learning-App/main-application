<script setup lang="ts">
import { useRoute } from "vue-router";

import LoginForm from "./LoginForm.vue";

const route = useRoute();
</script>

<template>
  <div>
    <h1 class="font-display text-xl font-semibold text-ink">Log in</h1>
    <p v-if="route.query.registered" class="mt-2 rounded-md bg-success/10 px-3 py-2 text-sm text-success">
      Account created. Log in below.
    </p>
    <p v-if="route.query.expired" role="status" class="mt-3 text-muted">Your session expired. Log in to return to your activity.</p>
    <LoginForm class="mt-6" />
  </div>
</template>
