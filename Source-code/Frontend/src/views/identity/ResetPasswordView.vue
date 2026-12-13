<script setup lang="ts">
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { confirmPasswordReset } from "@/lib/api/identity";
import { ApiError } from "@/lib/api/client";
import { flattenIssues, resetPasswordSchema } from "@/lib/validation/identity";

const route = useRoute();
const router = useRouter();

// `?token=` is the shape fastapi-users' own reset-confirm link uses, per
// Implementation doc §7's "Known Deviations": a stateless, single-use
// JWT link, not the original password-reset.md §4 proposal's separate
// DB-backed token table — this page follows that settled deviation.
const token = computed(() => (typeof route.query.token === "string" ? route.query.token : ""));

const form = reactive({ password: "", confirmPassword: "" });
const fieldErrors = ref<Record<string, string>>({});
const formError = ref<string | null>(null);
const isSubmitting = ref(false);

async function handleSubmit() {
  formError.value = null;
  const result = resetPasswordSchema.safeParse(form);
  if (!result.success) {
    fieldErrors.value = flattenIssues(result.error);
    return;
  }
  fieldErrors.value = {};
  isSubmitting.value = true;
  try {
    // Not live yet (Stage 5, "queued"): 404s today.
    await confirmPasswordReset(token.value, result.data.password);
    await router.push({ name: "login" });
  } catch (error) {
    if (error instanceof ApiError && error.code === "RESET_PASSWORD_BAD_TOKEN") {
      formError.value = "This reset link is invalid or has expired.";
    } else if (error instanceof ApiError && error.code === "RESET_PASSWORD_INVALID_PASSWORD") {
      formError.value = "That password is too easy to guess. Try a longer, less common phrase.";
    } else {
      formError.value = "Something went wrong. Please try again.";
    }
  } finally {
    isSubmitting.value = false;
  }
}
</script>

<template>
  <div>
    <h1 class="font-display text-xl font-semibold text-ink">Choose a new password</h1>

    <p v-if="!token" class="mt-4 text-sm text-danger">
      This link is missing its reset token. Request a new one from the
      <RouterLink :to="{ name: 'forgot-password' }" class="font-medium underline">forgot password</RouterLink>
      page.
    </p>

    <form v-else class="mt-6 space-y-4" novalidate @submit.prevent="handleSubmit">
      <div>
        <label for="reset-password" class="block text-sm font-medium text-ink">New password</label>
        <input
          id="reset-password"
          v-model="form.password"
          type="password"
          autocomplete="new-password"
          class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
        />
        <p v-if="fieldErrors.password" class="mt-1 text-sm text-danger">{{ fieldErrors.password }}</p>
      </div>

      <div>
        <label for="reset-confirm" class="block text-sm font-medium text-ink">Confirm new password</label>
        <input
          id="reset-confirm"
          v-model="form.confirmPassword"
          type="password"
          autocomplete="new-password"
          class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
        />
        <p v-if="fieldErrors.confirmPassword" class="mt-1 text-sm text-danger">
          {{ fieldErrors.confirmPassword }}
        </p>
      </div>

      <p v-if="formError" class="text-sm text-danger">{{ formError }}</p>

      <button
        type="submit"
        :disabled="isSubmitting"
        class="w-full rounded-md bg-accent py-2 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-60"
      >
        {{ isSubmitting ? "Saving…" : "Save new password" }}
      </button>
    </form>
  </div>
</template>
