<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";

import { confirmVerifyEmail } from "@/lib/api/identity";

/**
 * Lands here from the emailed verification link (`?token=`) and submits
 * automatically — there's nothing for the person to fill in, unlike
 * reset-password's new-password form.
 *
 * Per Implementation doc §7 ("Known Deviations"): this is a single-use
 * link token (fastapi-users' default `get_verify_router`), not the
 * original `email-verification.md` §4 proposal's typed 6-digit code —
 * that mechanism was superseded once the library's own default was
 * accepted for V1. Not live yet (Stage 4, "queued") — the call below
 * 404s today; wired against the committed contract ahead of time.
 */
const route = useRoute();
const token = computed(() => (typeof route.query.token === "string" ? route.query.token : ""));

type Status = "missing-token" | "pending" | "success" | "error";
const status = ref<Status>(token.value ? "pending" : "missing-token");

onMounted(async () => {
  if (!token.value) return;
  try {
    await confirmVerifyEmail(token.value);
    status.value = "success";
  } catch {
    status.value = "error";
  }
});
</script>

<template>
  <div class="text-center">
    <h1 class="font-display text-xl font-semibold text-ink">Verify your email</h1>

    <p v-if="status === 'missing-token'" class="mt-3 text-sm text-danger">
      This link is missing its verification token.
    </p>
    <p v-else-if="status === 'pending'" class="mt-3 text-sm text-muted">Confirming…</p>
    <p v-else-if="status === 'success'" class="mt-3 text-sm text-success">Your email is verified.</p>
    <p v-else class="mt-3 text-sm text-danger">This link is invalid or has expired.</p>

    <RouterLink :to="{ name: 'home' }" class="mt-6 inline-block text-sm font-medium text-accent hover:text-accent-strong">
      Continue
    </RouterLink>
  </div>
</template>
