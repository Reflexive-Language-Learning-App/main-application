<script setup lang="ts">
import { onErrorCaptured, onMounted, onUnmounted, ref } from "vue";

const offline = ref(!navigator.onLine);
const update = ref(false);
const failed = ref(false);
const listeners = new AbortController();
const { signal } = listeners;
function reload() { location.reload(); }
onErrorCaptured((error) => {
  console.error(error);
  failed.value = true;
  return false;
});
onMounted(() => {
  window.addEventListener("route-error", () => failed.value = true, { signal });
  window.addEventListener("offline", () => offline.value = true, { signal });
  window.addEventListener("online", () => offline.value = false, { signal });
  if (!import.meta.env.PROD || !navigator.serviceWorker) return;
  void navigator.serviceWorker.ready.then(registration => {
    update.value = !!registration.waiting;
    registration.addEventListener("updatefound", () => {
      const worker = registration.installing;
      worker?.addEventListener("statechange", () => {
        if (worker.state === "installed" && navigator.serviceWorker.controller) update.value = true;
      }, { signal });
    }, { signal });
  });
});
onUnmounted(() => listeners.abort());
</script>

<template>
  <main v-if="failed" class="public-page">
    <div role="alert">
      <h1>Unable to open this page</h1>
      <p>Check your connection and reload to try again.</p>
      <button class="public-action mt-4" @click="reload">Reload</button>
      <a class="public-action secondary ml-3" href="/app">Home</a>
    </div>
  </main>
  <template v-else>
    <div v-if="$route.name !== 'arena' && (offline || update)" role="status" class="bg-night-surface-raised p-2 text-center text-paper">
      <span v-if="offline">Offline. Reconnect before submitting answers.</span>
      <template v-else>Update ready. Close all Reflexive windows and tabs after practice to install it.
        <button class="ml-3 underline" @click="update = false">Dismiss</button>
      </template>
    </div>
    <router-view />
  </template>
</template>
