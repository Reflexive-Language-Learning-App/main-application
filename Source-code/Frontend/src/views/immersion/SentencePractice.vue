<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { sentenceRequest, syncGuest, type Action, type Note, type Mode, type Practice, type Preferences } from "@/lib/api/sentences";
import type { Topic } from "@/lib/api/lessons";
import { draft, failureMessage } from "@/lib/immersion/continuity";
import SupportNote from "./SupportNote.vue";
import SpanishAnswer from "./SpanishAnswer.vue";

const props = defineProps<{ topic?: Topic; language?: string }>();
const emit = defineEmits<{ prepare: [target: string]; review: [topic: string]; leave: []; refresh: [] }>();
const data = ref<Practice>();
const current = computed(() => data.value?.attempt);
const busy = ref(false);
const error = ref("");
const quiet = ref(false);
const typed = ref("");
const selected = ref<string[]>([]);
const entry = ref<InstanceType<typeof SpanishAnswer>>();
const exercise = ref<HTMLElement>();
const dialog = ref<HTMLDialogElement>();
const answer = computed(() => current.value?.mode === "cloze" ? typed.value : selected.value.join(" "));
watch(answer, value => {
  if (current.value && !current.value.result) draft("sentence." + current.value.token, value);
});

async function run(action: Action, mode?: Mode, preferences?: Preferences) {
  if (busy.value) return false;
  busy.value = true;
  error.value = "";
  const prior = current.value;
  try {
    if (action === "open") await syncGuest();
    const result: Practice = await sentenceRequest({
      topic: props.topic?.key, language: props.language,
      action, mode, preferences,
      token: prior?.token, answer: action === "grade" ? answer.value : undefined,
    });
    data.value = result;
    if (props.topic && result.due !== props.topic.due) emit("refresh");
    const item = result.attempt;
    if (prior && (item?.token !== prior.token || item?.result)) draft("sentence." + prior.token, "");
    if (item?.token !== prior?.token) {
      quiet.value = false;
      const saved = item ? draft("sentence." + item.token) : "";
      typed.value = item?.mode === "cloze" ? saved : "";
      selected.value = [];
      if (item?.mode === "jumbler") {
        let rest = saved;
        for (const _ of item.chunks) {
          const chunk = item.chunks.find(c => rest === c || rest.startsWith(c + " "));
          if (!chunk || selected.value.includes(chunk)) break;
          selected.value.push(chunk);
          rest = rest.slice(chunk.length).trim();
        }
      }
    }
    busy.value = false;
    await nextTick();
    if (item?.popup) {
      if (!dialog.value?.open) dialog.value?.showModal();
    } else if (item) {
      if (entry.value) entry.value.focus();
      else exercise.value?.querySelector<HTMLButtonElement>("button:enabled")?.focus();
    }
    return true;
  } catch (e) {
    error.value = failureMessage(e);
    return false;
  } finally { busy.value = false; }
}
async function proceed(note?: Note) {
  if (current.value?.popup && !await run("continue", undefined, { ...data.value!.preferences, quiet: quiet.value })) return;
  if (note?.due) review(note.key);
  else if (note) emit("prepare", note.key);
}
function review(key?: string) {
  if (props.topic && key) emit("review", key);
  else emit("prepare", "review");
}
onMounted(() => run("open"));
</script>

<template>
  <div class="sentence-layout" :class="{ split: current?.notes.length }">
    <section ref="exercise" class="practice" :aria-busy="busy">
      <p v-if="error" role="alert">{{ error }} <button class="secondary" @click="run('open')">Reload</button></p>
      <p v-if="!data && busy">Loading practice…</p>
      <template v-if="data">
        <p v-if="data.preferences.experimental" class="eyebrow mb-3">Experimental · Spanish sentence practice</p>
        <template v-if="!current">
          <button v-if="data.due" class="secondary" :disabled="busy" @click="review(topic?.key)">Review due words</button>
          <h2 class="mt-8">Sentence practice</h2>
          <p class="my-3" role="status">{{ !data.available ? "No active sentences available." : data.eligible ?
            data.eligible + " sentences available" : "Locked · Study or review a required topic word to unlock its sentences." }}</p>
          <div class="actions">
            <button v-for="mode in (['jumbler','cloze'] as const)" :key="mode" class="primary"
              :disabled="busy || !data.eligible" @click="run('start', mode)">{{ mode === "cloze" ? "Cloze" : "Jumbler" }}</button>
          </div>
          <p v-if="topic && data.available && !data.eligible" class="mt-5">
            <RouterLink class="text-accent underline" to="/app/settings/language">Language settings</RouterLink> · Unrestricted learning
          </p>
          <button class="mt-6 underline" @click="emit('leave')">Back to topic</button>
        </template>
        <template v-else>
          <p class="eyebrow">{{ current.mode }} · {{ current.mode === "cloze" ? "Type the missing verb" : data.preferences.experimental ? "Rebuild the example using the tiles" : "Build the sentence, time word first" }}</p>
          <h2 class="my-6">{{ current.translation }}</h2>
          <div v-if="current.result" role="status">
            <p>{{ current.result.correct ? "Correct" : "Compare your answer with this example" }}</p>
            <p v-if="!current.result.correct && answer" class="mt-3 break-words">Your answer · {{ answer }}</p>
            <p :lang="language" class="my-4 text-2xl">{{ current.result.solution }}</p>
            <p v-if="current.credits?.length" class="mb-4 text-sm text-muted">
              Tatoeba ·
              <a v-for="(credit, i) in current.credits" :key="credit.id"
                class="underline mr-2" :href="'https://tatoeba.org/en/sentences/show/' + credit.id"
                target="_blank" rel="noopener noreferrer">{{ i === 0 ? "Spanish" : "English" }} by {{ credit.author }}</a>
              <a class="underline" href="https://creativecommons.org/licenses/by/2.0/fr/" target="_blank" rel="noopener noreferrer">CC BY 2.0 FR</a>
            </p>
            <button class="primary" :disabled="busy" @click="run('next')">{{ data.eligible ? "Next sentence" : "Return to topic" }}</button>
          </div>
          <form v-else @submit.prevent="!busy && answer.trim() && (current.mode === 'cloze' || selected.length === current.chunks.length) && run('grade')">
            <template v-if="current.mode === 'jumbler'">
              <p class="my-4 text-xl" aria-live="polite" :lang="language">{{ answer || "___" }}</p>
              <div class="actions">
                <button v-for="chunk in current.chunks" :key="chunk" type="button" class="secondary" :lang="language"
                  :disabled="busy || selected.includes(chunk)" @click="selected.push(chunk)">{{ chunk }}</button>
                <button type="button" :disabled="busy || !selected.length" @click="selected.pop()">Undo</button>
              </div>
            </template>
            <template v-else>
              <p class="mb-2">Use the correct form of <em :lang="language">{{ current.infinitive }}</em>.</p>
              <p class="mb-4 text-xl" :lang="language">{{ current.prompt }}</p>
              <SpanishAnswer ref="entry" v-model="typed" :language="language" label="Missing verb" :disabled="busy || current.popup" />
            </template>
            <button class="primary" type="submit" :disabled="busy || !answer.trim() || (current.mode === 'jumbler' && selected.length !== current.chunks.length)">Check answer</button>
          </form>
          <dialog v-if="current.popup && current.notes.length" ref="dialog" aria-labelledby="prep-title" class="support"
            @cancel.prevent="proceed()" @keydown.esc.stop>
            <h2 id="prep-title">A little preparation may help</h2>
            <SupportNote v-for="note in current.notes" :key="note.key" :note="note" :language="language" :busy="busy" @prepare="proceed(note)" />
            <label class="my-4 block"><input v-model="quiet" type="checkbox" /> Don’t ask me again</label>
            <button class="rounded-xl border border-orange-400 px-5 py-3 text-orange-200" :disabled="busy" @click="proceed()">⚠ Continue anyway</button>
            <p v-if="error" role="alert">{{ error }}</p>
          </dialog>
          <button class="mt-5 underline" :disabled="busy" @click="run('exit')">End practice</button>
        </template>
      </template>
    </section>
    <aside v-if="current?.notes.length" class="notes" aria-labelledby="note-title">
      <h2 id="note-title">Do You Know?</h2>
      <div v-for="note in current.notes" :key="note.key" class="recommendation">
        <SupportNote :note="note" :language="language" :busy="busy" @prepare="proceed(note)" />
      </div>
    </aside>
  </div>
</template>

<style scoped>
.sentence-layout {
  display: grid;
  width: 100%;
  max-width: 860px;
  margin-inline: auto;
  grid-template-columns: minmax(0, 1fr);
  gap: clamp(16px, 2vw, 28px);
  align-items: start;
  overflow-wrap: anywhere;
}
.sentence-layout .practice { min-width: 0; width: 100%; margin: 0; }
.notes {
  border: 1px solid #414e76;
  background: #1d2648;
  padding: clamp(18px, 2vw, 26px);
  border-radius: 20px;
  color: #dfe5ff;
  line-height: 1.5;
}
.notes h2 { color: #c2b9ff; font: 600 1.3rem var(--font-display); }
.recommendation + .recommendation { margin-top: 1.25rem; border-top: 1px solid #44517b; padding-top: .4rem; }
@media (min-width: 62rem) {
  .sentence-layout.split { max-width: 1240px; grid-template-columns: minmax(0, 1fr) minmax(19rem, 30%); }
}
@media (max-width: 40rem) {
  .sentence-layout .practice { min-height: auto; }
}

h2 { font-size: 1.45rem; font-weight: 600; }
.actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }
.support { background: #242f54; color: #f4f5ff; border: 1px solid #526089; width: min(94%, 32rem); border-radius: 18px; padding: 1.5rem; margin: 1.5rem auto 0; }
dialog.support { margin: auto; }
dialog::backdrop { background: #080b1ccc; }
button:disabled { background: #374160; color: #cad0e5; }
input[type="checkbox"] { width: 1.15rem; height: 1.15rem; vertical-align: middle; margin-right: .4rem; }
</style>
