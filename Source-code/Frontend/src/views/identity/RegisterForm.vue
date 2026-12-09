<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { ApiError } from "@/lib/api/client";
import { flattenIssues, registerSchema } from "@/lib/validation/identity";
import { useAuthStore } from "@/store/auth";

const auth = useAuthStore();
const router = useRouter();

const form = reactive({ email: "", password: "", confirmPassword: "" });
const fieldErrors = ref<Record<string, string>>({});
const formError = ref<string | null>(null);
const isSubmitting = ref(false);

// registration.md §3: a duplicate email is a specific, user-facing error
// here — unlike login's deliberately generic one — because the person
// submitting is asserting "this is my email".
const ERROR_MESSAGES: Record<string, string> = {
  REGISTER_USER_ALREADY_EXISTS: "An account with that email already exists.",
  REGISTER_INVALID_PASSWORD: "That password doesn't meet the minimum requirements.",
};

async function handleSubmit() {
  formError.value = null;
  const result = registerSchema.safeParse(form);
  if (!result.success) {
    fieldErrors.value = flattenIssues(result.error);
    return;
  }
  fieldErrors.value = {};
  isSubmitting.value = true;
  try {
    await auth.register(result.data.email, result.data.password);
    // The register endpoint doesn't also log the caller in (it only
    // creates the account) — send them to log in explicitly rather than
    // assuming a session exists.
    await router.push({ name: "login", query: { registered: "1" } });
  } catch (error) {
    formError.value =
      error instanceof ApiError && error.code && ERROR_MESSAGES[error.code]
        ? ERROR_MESSAGES[error.code]
        : "Something went wrong. Please try again.";
  } finally {
    isSubmitting.value = false;
  }
}
</script>

<template>
  <form class="space-y-4" novalidate @submit.prevent="handleSubmit">
    <div>
      <label for="register-email" class="block text-sm font-medium text-ink">Email</label>
      <input
        id="register-email"
        v-model="form.email"
        type="email"
        autocomplete="email"
        class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
      />
      <p v-if="fieldErrors.email" class="mt-1 text-sm text-danger">{{ fieldErrors.email }}</p>
    </div>

    <div>
      <label for="register-password" class="block text-sm font-medium text-ink">Password</label>
      <input
        id="register-password"
        v-model="form.password"
        type="password"
        autocomplete="new-password"
        class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
      />
      <p v-if="fieldErrors.password" class="mt-1 text-sm text-danger">{{ fieldErrors.password }}</p>
      <!--
        No client-side strength meter: registration.md §4 puts the real
        verdict (zxcvbn score) server-side, Stage 3, not yet live — a
        rule-based client meter would teach the opposite lesson.
      -->
    </div>

    <div>
      <label for="register-confirm" class="block text-sm font-medium text-ink">Confirm password</label>
      <input
        id="register-confirm"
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
      {{ isSubmitting ? "Creating account…" : "Create account" }}
    </button>

    <p class="text-sm text-muted">
      Already have an account?
      <RouterLink :to="{ name: 'login' }" class="font-medium text-accent hover:text-accent-strong">
        Log in
      </RouterLink>
    </p>
  </form>
</template>
