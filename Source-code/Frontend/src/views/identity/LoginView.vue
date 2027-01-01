<script setup lang="ts">
import { ref } from "vue";
import { guestPreferences } from "@/lib/api/sentences";

import { useRoute } from "vue-router";

import LoginForm from "./LoginForm.vue";

const route = useRoute();
const guest = ref(guestPreferences() ?? { quiet: false, unrestricted: false, experimental: false });
const storageFailed = ref(false);
</script>

<template>
  <div>
    <h1 class="font-display text-xl font-semibold text-ink">Log in</h1>
    <p v-if="route.query.registered" class="mt-2 rounded-md bg-success/10 px-3 py-2 text-sm text-success">
      Account created. Log in below.
    </p>
    <p v-if="route.query.expired" role="status" class="mt-3 text-muted">Your session expired. Log in to return to your activity.</p>
    <LoginForm class="mt-6" />
    <details class="mt-5 text-sm" @change="storageFailed = !guestPreferences(guest)">
      <summary class="cursor-pointer">Spanish sentence preferences</summary>
      <p class="my-2">Saved on this device until login. Existing account settings take priority.</p>
      <label class="block"><input v-model="guest.quiet" type="checkbox" /> Hide preparation popups</label>
      <label class="block"><input v-model="guest.unrestricted" type="checkbox" /> Unrestricted learning</label>
      <label class="block"><input v-model="guest.experimental" type="checkbox" /> Experimental sentence engine</label>
      <p v-if="storageFailed" role="alert">Browser storage unavailable. Set preferences after login.</p>
    </details>
  </div>
</template>
