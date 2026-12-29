<script setup lang="ts">
/**
 * About index. App metadata is read from the built app itself
 * (`import.meta.env`/`PACKAGE_VERSION`, wired in `vite.config.ts`) rather
 * than hand-typed, so it can't drift from what's actually shipped.
 *
 * The contributor list is fetched from `public/contributors.json`, which
 * `scripts/generate-contributors.mjs` derives from `git log` — see that
 * file's header for why email, not display name, is the de-dup key.
 */
import { onMounted, ref } from "vue";
import { installed } from "@/standalone";
const reload = () => window.location.reload();

interface Contributor {
  name: string;
  commits: number;
  firstCommit: string;
  lastCommit: string;
}

const appVersion = __APP_VERSION__;
const contributors = ref<Contributor[] | null>(null);
const loadError = ref(false);

onMounted(async () => {
  try {
    const response = await fetch("/contributors.json");
    if (!response.ok) throw new Error("not ok");
    const body = (await response.json()) as { contributors: Contributor[] };
    contributors.value = body.contributors;
  } catch {
    loadError.value = true;
  }
});
</script>

<template>
  <!-- No own border/bg/padding: SettingsLayout.vue's panel already supplies
       the one bordered container every bucket sits inside (see
       SettingsCard.vue's comment for why a second box here was the bug). -->
  <section class="text-sm">
    <h2 class="font-display text-base font-semibold text-ink">Reflexive Language Learning App</h2>
    <p class="mt-1 text-muted">A multi-script language learning platform that pairs free-form, 
      user-driven immersion with a high-speed typing/vocabulary reflex arena. Learners build 
      vocabulary at their own pace, then push what they've studied into timed sprints that 
      train recall speed as well as recognition — across 10+ writing systems, with a custom 
      in-browser key-mapper so no OS keyboard switching is required.
    </p>
    <p class="mt-1 font-mono text-xs text-muted">v{{ appVersion }}</p>
    <button v-if="installed()" type="button" class="mt-3 rounded-md border border-line px-3 py-2 text-ink" @click="reload">Reload app</button>

    <h3 class="mt-4 font-medium text-ink">Built by</h3>
    <ul v-if="contributors" class="mt-2 space-y-1">
      <li v-for="c in contributors" :key="c.name" class="text-muted">
        <span class="font-medium text-ink">{{ c.name }}</span>
        — {{ c.commits }} commit{{ c.commits === 1 ? "" : "s" }}
        <span class="font-mono text-xs">({{ c.firstCommit }} – {{ c.lastCommit }})</span>
      </li>
    </ul>
    <p v-else-if="loadError" class="mt-2 text-muted">
      Couldn't load the contributor list (run <code class="font-mono text-xs">npm run generate:contributors</code>
      in Frontend/ if this is a dev build).
    </p>
    <p v-else class="mt-2 text-muted">Loading…</p>

    <nav class="mt-4 flex flex-col gap-1">
      <RouterLink
        :to="{ name: 'settings-about-privacy' }"
        class="text-accent hover:text-accent-strong pointer-coarse:flex pointer-coarse:min-h-11 pointer-coarse:items-center"
      >
        Privacy Policy
      </RouterLink>
      <RouterLink
        :to="{ name: 'settings-about-terms' }"
        class="text-accent hover:text-accent-strong pointer-coarse:flex pointer-coarse:min-h-11 pointer-coarse:items-center"
      >
        Terms & Conditions
      </RouterLink>
      <RouterLink
        :to="{ name: 'settings-about-acknowledgements' }"
        class="text-accent hover:text-accent-strong pointer-coarse:flex pointer-coarse:min-h-11 pointer-coarse:items-center"
      >
        Acknowledgements
      </RouterLink>
    </nav>
  </section>
</template>
