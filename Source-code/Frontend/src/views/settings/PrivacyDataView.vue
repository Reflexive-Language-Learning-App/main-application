<script setup lang="ts">
/**
 * Privacy & Data.
 *
 * "Account deletion" is real, but is deliberately labeled and explained
 * as *deactivation* here, not deletion: `account.py`'s `DELETE /users/me`
 * sets `is_active = false` and revokes every session — "No hard delete"
 * is an explicit open decision (#7) in the Implementation doc, not an
 * oversight. Calling this "Delete account" in the UI would promise
 * something the backend doesn't do.
 *
 * Visibility settings and data export have no backend at all, so they're
 * `StubToggle`/`StubAction`.
 */
import { ref } from "vue";
import { useRouter } from "vue-router";

import { ApiError } from "@/lib/api/client";
import { useAuthStore } from "@/store/auth";

import SettingsCard from "@/components/settings/SettingsCard.vue";
import StubAction from "@/components/settings/StubAction.vue";
import StubToggle from "@/components/settings/StubToggle.vue";

const auth = useAuthStore();
const router = useRouter();

const confirming = ref(false);
const password = ref("");
const busy = ref(false);
const error = ref<string | null>(null);

async function submitDeactivate() {
  busy.value = true;
  error.value = null;
  try {
    await auth.deactivateAccount(password.value);
  } catch (err) {
    error.value =
      err instanceof ApiError && err.code === "CURRENT_PASSWORD_INCORRECT"
        ? "That password isn't right."
        : "Couldn't deactivate your account. Please try again.";
    busy.value = false;
    return;
  }
  await router.push({ name: "login" });
}
</script>

<template>
  <SettingsCard title="Visibility">
    <StubToggle
      id="profile-visibility"
      label="Make my profile visible to other learners"
      help="There's no profile-visibility concept on the backend yet."
    />
  </SettingsCard>

  <SettingsCard title="Your data">
    <StubAction
      label="Download my data"
      help="Data export isn't implemented yet — this wouldn't produce a real file."
    />
  </SettingsCard>

  <SettingsCard title="Deactivate account" description="This isn't permanent deletion — see below.">
    <p class="text-muted">
      Deactivating signs you out everywhere and blocks future logins. Nothing is permanently
      erased by this (there's no hard-delete yet); if you want your data actually removed, that
      still has to be requested separately.
    </p>

    <button
      v-if="!confirming"
      type="button"
      class="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink hover:border-danger hover:text-danger"
      @click="confirming = true"
    >
      Deactivate account
    </button>
    <form v-else class="max-w-sm space-y-2" @submit.prevent="submitDeactivate">
      <label class="block">
        <span class="text-xs font-medium text-muted">Confirm with your password</span>
        <input
          v-model="password"
          type="password"
          required
          class="mt-1 w-full rounded-md border border-line px-2 py-1.5 text-sm text-ink"
        />
      </label>
      <div class="flex gap-2">
        <button
          type="submit"
          :disabled="busy"
          class="rounded-md bg-danger px-3 py-1.5 text-sm font-medium text-white disabled:opacity-60"
        >
          Yes, deactivate my account
        </button>
        <button
          type="button"
          class="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink"
          @click="confirming = false"
        >
          Cancel
        </button>
      </div>
      <p v-if="error" role="alert" class="text-danger">{{ error }}</p>
    </form>
  </SettingsCard>
</template>
