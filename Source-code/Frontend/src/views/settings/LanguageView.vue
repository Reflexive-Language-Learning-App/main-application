<script setup lang="ts">
import { ref, watch } from "vue";
import SettingsCard from "@/components/settings/SettingsCard.vue";
import { readPreferences, sentenceRequest, syncGuest, type Preferences } from "@/lib/api/sentences";
import { languagePreference } from "@/lib/immersion/continuity";
import { studyLanguages } from "@/lib/immersion/languages";
import { keyboardView, modes, physical } from "@/lib/immersion/preferences";

const language = ref(studyLanguages.find(item => item.code === languagePreference())?.code ?? studyLanguages[0].code);
const prefs = ref<Preferences>();
const saving = ref(false);
const error = ref("");
const message = ref("");
let generation = 0;

async function load() {
  const id = ++generation;
  const code = language.value;
  prefs.value = undefined;
  error.value = message.value = "";
  try {
    await syncGuest();
    const result = await readPreferences(code);
    if (id === generation) prefs.value = result;
  } catch {
    if (id === generation) error.value = "Couldn’t load your sentence preferences.";
  }
}

async function change(key: keyof Preferences, event: Event) {
  if (!prefs.value || saving.value) return;
  const input = event.target as HTMLInputElement;
  const previous = prefs.value;
  const next = { ...previous, [key]: input.checked };
  saving.value = true;
  error.value = message.value = "";
  try {
    const result = await sentenceRequest({ action: "save", language: language.value, preferences: next });
    if (key === "experimental" && result.preferences.experimental !== next.experimental) {
      input.checked = previous.experimental ?? false;
      error.value = "The server couldn't switch sentence engines. Please try again later.";
      return;
    }
    prefs.value = result.preferences;
    message.value = "Saved to your account.";
  } catch {
    input.checked = previous[key] ?? false;
    error.value = "Couldn’t save this change. Check your connection and try again.";
  } finally {
    saving.value = false;
  }
}
watch(language, code => { languagePreference(code); void load(); }, { immediate: true });
</script>

<template>
  <SettingsCard title="Language">
    <label class="row">Study language
      <select v-model="language" :disabled="saving">
        <option v-for="item in studyLanguages" :key="item.code" :value="item.code">{{ item.label }}</option>
      </select>
    </label>
  </SettingsCard>
  <SettingsCard title="Sentence practice" description="These preferences follow your account for the selected language.">
    <fieldset v-if="prefs" :disabled="saving" :aria-busy="saving">
      <label class="setting">
        <input type="checkbox" :checked="prefs.quiet" @change="change('quiet', $event)" />
        <span>Hide preparation popups
          <small>“Do You Know?” still shows words you can study or review.</small>
        </span>
      </label>
      <label class="setting">
        <input type="checkbox" :checked="prefs.unrestricted" @change="change('unrestricted', $event)" />
        <span>Unrestricted learning
          <small>Skip vocabulary locks and preparation popups. Your progress and review dates stay the same.</small>
        </span>
      </label>
      <label class="setting">
        <input type="checkbox" role="switch" :checked="prefs.experimental ?? false"
          @change="change('experimental', $event)" />
        <span>Experimental sentence engine
          <small>Practise Spanish with a small set of translated examples from Tatoeba. Each engine keeps its own place. Switch back anytime.</small>
        </span>
      </label>
    </fieldset>
    <p v-if="error" role="alert">{{ error }}
      <button v-if="!prefs" class="text-accent underline" @click="load">Retry</button>
    </p>
    <p v-else role="status" class="text-muted">{{ saving ? "Saving…" : prefs ? message : "Loading preferences…" }}</p>
  </SettingsCard>
  <SettingsCard title="Keyboard" description="Saved in this browser.">
    <label class="row">Keyboard guide
      <select v-model="keyboardView"><option v-for="mode in modes" :key="mode">{{ mode }}</option></select>
    </label>
    <label class="row">Input method
      <select v-model="physical">
        <option value="on">Arena keys</option>
        <option value="off">System keyboard</option>
      </select>
    </label>
  </SettingsCard>
</template>

<style scoped>
.row { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .6rem; }
.setting { display: flex; gap: .85rem; padding: .75rem 0; cursor: pointer; }
.setting input { flex: none; width: 1.2rem; height: 1.2rem; margin-top: .15rem; accent-color: #9283ff; }
.setting small { display: block; color: #bbc4e2; margin-top: .25rem; font-size: .875rem; }
select { max-width: 100%; border-radius: .6rem; }
[role="status"] { min-height: 1.5rem; }
[role="alert"] { color: #ffc6b5; }
</style>
