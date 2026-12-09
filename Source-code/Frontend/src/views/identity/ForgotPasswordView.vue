<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { requestPasswordReset } from "@/lib/api/identity";
import { flattenIssues, forgotPasswordSchema } from "@/lib/validation/identity";

const router = useRouter();
const form = reactive({ email: "" });
const fieldErrors = ref<Record<string, string>>({});
const isSubmitting = ref(false);

async function handleSubmit() {
  const result = forgotPasswordSchema.safeParse(form);
  if (!result.success) {
    fieldErrors.value = flattenIssues(result.error);
    return;
  }
  fieldErrors.value = {};
  isSubmitting.value = true;
  try {
    // password-reset.md §3: this endpoint responds identically whether
    // or not the email exists, specifically so the form can't be used to
    // enumerate registered accounts — so the UI always proceeds to the
    // same interstitial, never a "no account found" error.
    //
    // Not live yet (Stage 5, "queued"): this call 404s today. Wired
    // against the committed contract so nothing here changes once it ships.
    await requestPasswordReset(result.data.email);
  } catch {
    // Same reasoning as above: don't let a network-level failure leak
    // account existence either — proceed to the interstitial regardless.
  } finally {
    isSubmitting.value = false;
  }
  await router.push({ name: "check-email", query: { context: "password-reset" } });
}
</script>

<template>
  <div>
    <h1 class="font-display text-xl font-semibold text-ink">Reset your password</h1>
    <p class="mt-2 text-sm text-muted">Enter your email and we'll send you a reset link.</p>

    <form class="mt-6 space-y-4" novalidate @submit.prevent="handleSubmit">
      <div>
        <label for="forgot-email" class="block text-sm font-medium text-ink">Email</label>
        <input
          id="forgot-email"
          v-model="form.email"
          type="email"
          autocomplete="email"
          class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
        />
        <p v-if="fieldErrors.email" class="mt-1 text-sm text-danger">{{ fieldErrors.email }}</p>
      </div>

      <button
        type="submit"
        :disabled="isSubmitting"
        class="w-full rounded-md bg-accent py-2 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-60"
      >
        {{ isSubmitting ? "Sending…" : "Send reset link" }}
      </button>

      <p class="text-sm text-muted">
        <RouterLink :to="{ name: 'login' }" class="hover:text-ink">Back to login</RouterLink>
      </p>
    </form>
  </div>
</template>
