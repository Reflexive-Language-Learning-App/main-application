<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import { ApiError } from "@/lib/api/client";
import { useAuthStore } from "@/store/auth";

const auth = useAuthStore();

// null = still checking. The real answer comes from an actual cookie round
// trip (`identity.ts` `cookiesAvailable`), not from guessing the browser.
const cookiesOk = ref<boolean | null>(null);
const busy = ref(false);
const error = ref<string | null>(null);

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
  busy.value = true;
  error.value = null;
  try {
    await auth.setUseBoth(wanted);
  } catch (err) {
    input.checked = !wanted; // the switch didn't happen; show the truth
    error.value =
      err instanceof ApiError && err.code === "COOKIES_UNAVAILABLE"
        ? "Your browser blocks cross-site cookies, so this can't be turned on here."
        : "Couldn't change this setting. Please try again.";
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div>
    <h1 class="font-display text-2xl font-semibold text-ink">Settings</h1>
    <dl class="mt-6 max-w-md rounded-xl border border-line bg-surface p-4 text-sm">
      <dt class="text-muted">Email</dt>
      <dd class="mt-1 font-medium text-ink">{{ auth.email }}</dd>
    </dl>

    <section class="mt-6 max-w-md rounded-xl border border-line bg-surface p-4 text-sm">
      <h2 class="font-medium text-ink">Extra security</h2>
      <p class="mt-1 text-muted">
        Signed in with: <span class="font-medium text-ink" data-testid="session-mode">{{ modeLabel }}</span>
      </p>

      <label class="mt-4 flex items-start gap-3" :class="{ 'opacity-60': cookiesOk === false }">
        <input
          id="use-both"
          type="checkbox"
          class="mt-1"
          :checked="auth.usesBoth"
          :disabled="busy || cookiesOk !== true"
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

      <p v-if="cookiesOk === null" class="mt-3 text-muted">Checking what your browser supports…</p>
      <p v-else-if="cookiesOk === false" class="mt-3 text-muted" role="status">
        Your browser blocks cross-site cookies (Safari does this by default), so you're using the
        bearer-token fallback and this option isn't available.
      </p>
      <p v-if="error" class="mt-3 text-red-600" role="alert">{{ error }}</p>
    </section>

    <!--
      Stage 6 (`GET/PATCH/DELETE /api/identity/users/me`, `POST
      /users/me/password`) is already mounted server-side (`account.py`,
      wired in `routes.py`) — this view just doesn't call it yet.
      Deliberately no inert buttons until this UI is actually built
      against it.
    -->
    <p class="mt-4 max-w-md text-sm text-muted">
      Changing your email or password, and deleting your account, arrive with the next identity stage.
    </p>
  </div>
</template>
