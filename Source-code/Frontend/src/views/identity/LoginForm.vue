<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { ApiError } from "@/lib/api/client";
import { flattenIssues, loginSchema } from "@/lib/validation/identity";
import { navigateAfterLogin } from "@/router/navigate-after-login";
import { useAuthStore } from "@/store/auth";

const auth = useAuthStore();
const route = useRoute();
const router = useRouter();

const form = reactive({ email: "", password: "" });
const fieldErrors = ref<Record<string, string>>({});
const formError = ref<string | null>(null);
const isSubmitting = ref(false);

// registration.md §3 allows a specific duplicate-email error on sign-up, but
// login stays deliberately generic: one message for "no such account" and
// "wrong password" alike, so this form can't be used to probe which emails
// are registered.
const ERROR_MESSAGES: Record<string, string> = {
  LOGIN_BAD_CREDENTIALS: "Incorrect email or password.",
  LOGIN_USER_NOT_VERIFIED: "Verify your email before logging in.",
};

async function handleSubmit() {
  formError.value = null;
  const result = loginSchema.safeParse(form);
  if (!result.success) {
    fieldErrors.value = flattenIssues(result.error);
    return;
  }
  fieldErrors.value = {};
  isSubmitting.value = true;
  try {
    await auth.login(result.data.email, result.data.password);
    await navigateAfterLogin(router, route.query.redirect);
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
      <label for="login-email" class="block text-sm font-medium text-ink">Email</label>
      <input
        id="login-email"
        v-model="form.email"
        type="email"
        autocomplete="email"
        class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
      />
      <p v-if="fieldErrors.email" class="mt-1 text-sm text-danger">{{ fieldErrors.email }}</p>
    </div>

    <div>
      <div class="flex items-baseline justify-between">
        <label for="login-password" class="block text-sm font-medium text-ink">Password</label>
        <RouterLink :to="{ name: 'forgot-password' }" class="text-sm text-muted hover:text-ink">
          Forgot password?
        </RouterLink>
      </div>
      <input
        id="login-password"
        v-model="form.password"
        type="password"
        autocomplete="current-password"
        class="mt-1 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-accent focus:outline-none"
      />
      <p v-if="fieldErrors.password" class="mt-1 text-sm text-danger">{{ fieldErrors.password }}</p>
    </div>

    <p v-if="formError" class="text-sm text-danger">{{ formError }}</p>

    <button
      type="submit"
      :disabled="isSubmitting"
      class="w-full rounded-md bg-accent py-2 text-sm font-semibold text-white hover:bg-accent-strong disabled:opacity-60"
    >
      {{ isSubmitting ? "Logging in…" : "Log in" }}
    </button>

    <p class="text-sm text-muted">
      New here?
      <RouterLink :to="{ name: 'register' }" class="font-medium text-accent hover:text-accent-strong">
        Create an account
      </RouterLink>
    </p>
  </form>
</template>
