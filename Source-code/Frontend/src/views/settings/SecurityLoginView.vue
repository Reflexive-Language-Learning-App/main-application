<script setup lang="ts">
/**
 * Security & Login.
 *
 * Real, wired to the backend:
 *  - Password change (Stage 6, `POST /users/me/password`).
 *  - "Use both cookie and bearer token" (§13's hybrid-transport toggle) —
 *    moved here verbatim from the old flat `SettingsView.vue`; the ids
 *    (`#use-both`, `data-testid="session-mode"`) and messaging are kept
 *    identical on purpose so this is a relocation, not a rewrite, of the
 *    behavior `settings.view.spec.ts` exercises.
 *  - "Sign out everywhere" (`POST /logout-all`) — genuinely ends every
 *    session including this device's, so it finishes by sending the
 *    caller to `/login` the same way `AppLayout`'s own logout does.
 *
 * Stubs (`StubToggle`): two-factor authentication, a per-device active
 * sessions *list*, and connected (OAuth) accounts. None of these exist
 * server-side — OAuth is explicitly deferred to Stage 8 ("queued"), 2FA
 * is nowhere in the Implementation doc's stage table, and there is no
 * route that enumerates a user's live sessions (`logout-all` can end
 * them all at once, but can't list them one by one).
 */
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import { ApiError } from "@/lib/api/client";
import { useAuthStore } from "@/store/auth";

import SettingsCard from "@/components/settings/SettingsCard.vue";
import StubToggle from "@/components/settings/StubToggle.vue";

const auth = useAuthStore();
const router = useRouter();

// --- Password change --------------------------------------------------
const currentPassword = ref("");
const newPassword = ref("");
const confirmPassword = ref("");
const pwBusy = ref(false);
const pwError = ref<string | null>(null);
const pwSuccess = ref<string | null>(null);

async function submitPasswordChange() {
  pwError.value = null;
  pwSuccess.value = null;
  if (newPassword.value !== confirmPassword.value) {
    pwError.value = "Those two don't match.";
    return;
  }
  pwBusy.value = true;
  try {
    await auth.changePassword(currentPassword.value, newPassword.value);
    pwSuccess.value = "Password changed. You're still signed in here; everywhere else is signed out.";
    currentPassword.value = "";
    newPassword.value = "";
    confirmPassword.value = "";
  } catch (err) {
    if (err instanceof ApiError && err.code === "CURRENT_PASSWORD_INCORRECT") {
      pwError.value = "That password isn't right.";
    } else if (err instanceof ApiError && err.code === "NEW_PASSWORD_SAME_AS_CURRENT") {
      pwError.value = "That's your current password — pick a different one.";
    } else if (err instanceof ApiError && err.code === "UPDATE_USER_INVALID_PASSWORD") {
      pwError.value = "That new password is too weak.";
    } else {
      pwError.value = "Couldn't change your password. Please try again.";
    }
  } finally {
    pwBusy.value = false;
  }
}

// --- Hybrid transport toggle (§13), relocated from the old SettingsView ---
const cookiesOk = ref<boolean | null>(null);
const toggleBusy = ref(false);
const toggleError = ref<string | null>(null);

onMounted(async () => {
  cookiesOk.value = await auth.checkCookieSupport();
});

const modeLabel = computed(() => {
  switch (auth.transport) {
    case "both":
      return "Cookie + bearer token (extra security)";
    case "cookie":
      return "Secure cookie";
    case "bearer":
      return "Bearer token (fallback)";
    default:
      return "Unknown";
  }
});

async function onToggle(event: Event) {
  const input = event.target as HTMLInputElement;
  const wanted = input.checked;
  toggleBusy.value = true;
  toggleError.value = null;
  try {
    await auth.setUseBoth(wanted);
  } catch (err) {
    input.checked = !wanted;
    toggleError.value =
      err instanceof ApiError && err.code === "COOKIES_UNAVAILABLE"
        ? "Your browser blocks cross-site cookies, so this can't be turned on here."
        : "Couldn't change this setting. Please try again.";
  } finally {
    toggleBusy.value = false;
  }
}

// --- Sign out everywhere (logout-all) ----------------------------------
const signOutBusy = ref(false);
const signOutConfirming = ref(false);

async function confirmSignOutEverywhere() {
  signOutBusy.value = true;
  try {
    await auth.signOutEverywhere();
  } finally {
    signOutBusy.value = false;
  }
  await router.push({ name: "login" });
}
</script>

<template>
  <SettingsCard title="Password">
    <form class="max-w-sm space-y-2" @submit.prevent="submitPasswordChange">
      <label class="block">
        <span class="text-xs font-medium text-muted">Current password</span>
        <input
          v-model="currentPassword"
          type="password"
          required
          class="mt-1 w-full rounded-md border border-line px-2 py-1.5 text-sm text-ink"
        />
      </label>
      <label class="block">
        <span class="text-xs font-medium text-muted">New password</span>
        <input
          v-model="newPassword"
          type="password"
          required
          class="mt-1 w-full rounded-md border border-line px-2 py-1.5 text-sm text-ink"
        />
      </label>
      <label class="block">
        <span class="text-xs font-medium text-muted">Confirm new password</span>
        <input
          v-model="confirmPassword"
          type="password"
          required
          class="mt-1 w-full rounded-md border border-line px-2 py-1.5 text-sm text-ink"
        />
      </label>
      <button
        type="submit"
        :disabled="pwBusy"
        class="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-white hover:bg-accent-strong disabled:opacity-60"
      >
        Change password
      </button>
      <p v-if="pwError" role="alert" class="text-danger">{{ pwError }}</p>
      <p v-if="pwSuccess" role="status" class="text-success">{{ pwSuccess }}</p>
    </form>
  </SettingsCard>

  <SettingsCard title="Extra security">
    <p class="text-muted">
      Signed in with: <span class="font-medium text-ink" data-testid="session-mode">{{ modeLabel }}</span>
    </p>

    <label class="flex items-start gap-3" :class="{ 'opacity-60': cookiesOk === false }">
      <input
        id="use-both"
        type="checkbox"
        class="mt-1"
        :checked="auth.usesBoth"
        :disabled="toggleBusy || cookiesOk !== true"
        aria-describedby="use-both-help"
        @change="onToggle"
      />
      <span>
        <span class="font-medium text-ink">Use both cookie and bearer token</span>
        <span id="use-both-help" class="mt-1 block text-muted">
          Every request must then carry your secure cookie <em>and</em> a matching token, so
          neither one alone is enough to use your session. This protects against a stolen token
          or a forged request; it can't stop a malicious script running on the page itself.
        </span>
      </span>
    </label>

    <p v-if="cookiesOk === null" class="text-muted">Checking what your browser supports…</p>
    <p v-else-if="cookiesOk === false" role="status" class="text-muted">
      Your browser blocks cross-site cookies (Safari does this by default), so you're using the
      bearer-token fallback and this option isn't available.
    </p>
    <p v-if="toggleError" role="alert" class="text-danger">{{ toggleError }}</p>
  </SettingsCard>

  <SettingsCard title="Active sessions">
    <div>
      <button
        v-if="!signOutConfirming"
        type="button"
        class="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink hover:border-danger hover:text-danger"
        @click="signOutConfirming = true"
      >
        Sign out everywhere
      </button>
      <div v-else class="space-y-2">
        <p class="text-muted">
          This ends every signed-in session on every device, including this one — you'll be sent
          to the login page.
        </p>
        <div class="flex gap-2">
          <button
            type="button"
            :disabled="signOutBusy"
            class="rounded-md bg-danger px-3 py-1.5 text-sm font-medium text-white disabled:opacity-60"
            @click="confirmSignOutEverywhere"
          >
            Yes, sign out everywhere
          </button>
          <button
            type="button"
            class="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink"
            @click="signOutConfirming = false"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>

    <StubToggle
      id="active-sessions-list"
      label="See each device individually"
      help="There's no route yet that lists sessions one by one — only the all-at-once sign-out above exists."
    />
  </SettingsCard>

  <SettingsCard title="More security">
    <StubToggle
      id="two-factor"
      label="Two-factor authentication"
      help="Not implemented on the backend yet."
    />
    <StubToggle
      id="connected-accounts"
      label="Connected accounts (Google, etc.)"
      help="OAuth sign-in is deferred (Implementation doc Stage 8, still queued)."
    />
  </SettingsCard>
</template>
