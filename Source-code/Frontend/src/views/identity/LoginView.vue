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
    <LoginForm class="mt-6" />
  </div>
</template>
