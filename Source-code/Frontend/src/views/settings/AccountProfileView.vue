<script setup lang="ts">
/**
 * Account & Profile. Of the fields the redesign's bucket list names
 * (name, email, username, display preferences), only `email` exists on
 * the backend at all (`User` has `id`, `email`, `hashed_password`,
 * `is_active`, `is_superuser`, `is_verified`, `is_guest` —
 * `identity/models.py`): there is no `name` or `username` column and
 * nothing resembling a display-preference store. Email change is wired
 * for real against Stage 6 (`PATCH /users/me`, `account.py`); the other
 * three get `StubToggle`/a disabled-looking field rather than a form
 * that would submit to nowhere.
 */
import { onMounted, ref } from "vue";

import { ApiError } from "@/lib/api/client";
import { getMe, requestVerifyEmail } from "@/lib/api/identity";
import { useAuthStore } from "@/store/auth";

import SettingsCard from "@/components/settings/SettingsCard.vue";
import StubToggle from "@/components/settings/StubToggle.vue";

const auth = useAuthStore();

const isVerified = ref<boolean | null>(null);
const resendBusy = ref(false);
const resendMessage = ref<string | null>(null);
const resendError = ref<string | null>(null);

const editingEmail = ref(false);
const newEmail = ref("");
const currentPassword = ref("");
const busy = ref(false);
const error = ref<string | null>(null);
const success = ref<string | null>(null);

onMounted(async () => {
  try {
    const me = await getMe();
    isVerified.value = me.is_verified;
  } catch {
    // Non-fatal: email still shows from `auth.email`; badge simply stays hidden.
  }
});

async function handleResendVerification() {
  if (!auth.email) return;
  resendBusy.value = true;
  resendMessage.value = null;
  resendError.value = null;
  try {
    await requestVerifyEmail(auth.email);
    resendMessage.value = "Verification link sent. Check your inbox.";
  } catch {
    resendError.value = "Couldn't send the verification email. Please try again.";
  } finally {
    resendBusy.value = false;
  }
}

function startEdit() {
  newEmail.value = auth.email ?? "";
  currentPassword.value = "";
  error.value = null;
  success.value = null;
  editingEmail.value = true;
}

async function submitEmailChange() {
  busy.value = true;
  error.value = null;
  try {
    await auth.changeEmail(newEmail.value, currentPassword.value);
    isVerified.value = false;
    resendMessage.value = null;
    success.value = "Email changed. A verification link has been sent to the new address.";
    editingEmail.value = false;
  } catch (err) {
    if (err instanceof ApiError && err.code === "CURRENT_PASSWORD_INCORRECT") {
      error.value = "That password isn't right.";
    } else if (err instanceof ApiError && err.code === "UPDATE_USER_EMAIL_ALREADY_EXISTS") {
      error.value = "That email is already in use by another account.";
    } else {
      error.value = "Couldn't change your email. Please try again.";
    }
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <SettingsCard title="Account & Profile">
    <div>
      <dt class="font-medium text-ink">Email</dt>
      <dd class="mt-1 flex flex-wrap items-center gap-2 text-muted">
        <span>{{ auth.email }}</span>
        <span
          v-if="isVerified === true"
          class="rounded-full bg-success/15 px-2 py-0.5 text-xs font-medium text-success"
        >
          Verified
        </span>
        <span
          v-else-if="isVerified === false"
          class="rounded-full bg-danger/15 px-2 py-0.5 text-xs font-medium text-danger"
        >
          Unverified
        </span>
      </dd>

      <div v-if="isVerified === false && !editingEmail" class="mt-2">
        <button
          type="button"
          :disabled="resendBusy"
          class="rounded-md border border-accent px-3 py-1.5 text-sm font-medium text-accent hover:bg-accent hover:text-white disabled:opacity-60"
          @click="handleResendVerification"
        >
          {{ resendBusy ? "Sending…" : "Resend verification email" }}
        </button>
        <p v-if="resendMessage" role="status" class="mt-2 text-success">{{ resendMessage }}</p>
        <p v-if="resendError" role="alert" class="mt-2 text-danger">{{ resendError }}</p>
      </div>

      <form v-if="editingEmail" class="mt-3 max-w-sm space-y-2" @submit.prevent="submitEmailChange">
        <label class="block">
          <span class="text-xs font-medium text-muted">New email</span>
          <input
            v-model="newEmail"
            type="email"
            required
            class="mt-1 w-full rounded-md border border-line px-2 py-1.5 text-sm text-ink"
          />
        </label>
        <label class="block">
          <span class="text-xs font-medium text-muted">Current password</span>
          <input
            v-model="currentPassword"
            type="password"
            required
            class="mt-1 w-full rounded-md border border-line px-2 py-1.5 text-sm text-ink"
          />
        </label>
        <div class="flex gap-2 pt-1">
          <button
            type="submit"
            :disabled="busy"
            class="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-white hover:bg-accent-strong disabled:opacity-60"
          >
            Save
          </button>
          <button
            type="button"
            class="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink"
            @click="editingEmail = false"
          >
            Cancel
          </button>
        </div>
      </form>
      <button
        v-else
        type="button"
        class="mt-2 rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink hover:border-accent"
        @click="startEdit"
      >
        Change email
      </button>

      <p v-if="error" role="alert" class="mt-2 text-danger">{{ error }}</p>
      <p v-if="success" role="status" class="mt-2 text-success">{{ success }}</p>
    </div>

    <hr class="border-line" />

    <StubToggle
      id="display-name-enabled"
      label="Display name"
      help="No name field exists on your account yet — there's nowhere to type one."
    />
    <StubToggle
      id="username-enabled"
      label="Username"
      help="No username field exists on your account yet."
    />
    <StubToggle
      id="display-prefs-enabled"
      label="Show display name instead of email around the app"
      help="Depends on the name field above, so it isn't available either."
    />
  </SettingsCard>
</template>
