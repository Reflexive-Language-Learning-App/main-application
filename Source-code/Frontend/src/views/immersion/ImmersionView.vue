<script setup lang="ts">
import { draft, failureMessage, languagePreference, progressChanged } from "@/lib/immersion/continuity";
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { catalogue, move, type Catalogue, type Step, type Topic } from "@/lib/api/lessons";
import "../learning.css";
import { useRoute, useRouter } from "vue-router";
import SentencePractice from "./SentencePractice.vue";
import TopicModes from "./TopicModes.vue";
import TopicLibrary from "./TopicLibrary.vue";
import SpanishAnswer from "./SpanishAnswer.vue";
import StudyView from "./StudyView.vue";

const data = ref<Catalogue>();
const step = ref<Step>();
const topic = ref<Topic>();
const library = ref<InstanceType<typeof TopicLibrary>>();
const route = useRoute();
const router = useRouter();
const reviewing = computed(() => route.query.view === "review");
const sentences = computed(() => route.query.view === "sentences");
const selected = computed(() => data.value?.topics.find(t => t.key === route.query.topic));
const origin = computed(() => data.value?.topics.find(t => t.key === route.query.returnTo));
const choosing = computed(() => selected.value && !route.query.view && !step.value);
const basic = computed(() => route.query.view === "words");
const child = computed(() => Boolean(sentences.value || route.query.topic || reviewing.value || basic.value));
let generation = 0;
let libraryScroll = 0;
onBeforeUnmount(() => { generation++; });
const dismissed = ref(false);
const busy = ref(false);
const failed = ref("");
const stale = ref(false);
const retryButton = ref<HTMLButtonElement>();
watch(failed, async message => { if (message) { await nextTick(); retryButton.value?.focus(); } });
const heading = ref<HTMLElement>();
let opener: HTMLElement | null = null;
const events = new AbortController();
window.addEventListener("online", () => {
  if (failed.value && !busy.value) void load();
}, { signal: events.signal });
window.addEventListener("storage", e => {
  if (e.key !== "immersion.changed") return;
  if (child.value || busy.value) stale.value = true;
  else void refresh();
}, { signal: events.signal });
onBeforeUnmount(() => events.abort());

function recordAnswer() {
  if (!data.value || !reviewing.value) return;
  data.value.due = Math.max(0, data.value.due - 1);
  if (selected.value) selected.value.due = Math.max(0, selected.value.due - 1);
}
const feedback = ref("");
const typed = ref("");
watch(typed, value => {
  if (step.value?.token) draft("lesson." + step.value.token, value);
}, { flush: "sync" });
const entry = ref<InstanceType<typeof SpanishAnswer>>();
const panel = ref<HTMLElement>();
const titles = {
  study: "Meet the word",
  recognise: "Choose the word",
  recall: "Recall",
  recap: "Lesson recap",
  done: "Lesson complete",
};

async function focus() {
  await nextTick();
  (entry.value ?? panel.value?.querySelector<HTMLElement>("[data-first]"))?.focus();
}
function open(query: { topic?: string; view?: string }) {
  if (!child.value && document.activeElement instanceof HTMLElement) opener = document.activeElement;
  const target = { name: "study", query: { language: route.query.language ?? data.value?.language, ...query } };
  if (child.value) void router.replace(target);
  else void router.push(target);
}
function choose(view: "vocabulary" | "review" | "sentences") {
  if (!selected.value) return;
  void router.push({ name: "study", query: { language: data.value?.language, topic: selected.value.key, view } });
}
function prepare(target: string, review = false) {
  if (!selected.value) return;
  void router.push({ name: "study", query: {
    language: data.value?.language, topic: target, view: review ? "review" : "vocabulary",
    returnTo: selected.value.key,
  } });
}
function home(review = false) {
  if (review) {
    if (reviewing.value) return;
    if (selected.value) choose("review");
    else open({ view: "review" });
  } else if (child.value) router.back();
}
function back() {
  if (child.value || !library.value) router.back();
  else library.value.back();
}
async function load() {
  const id = ++generation;
  const key = route.query.topic;
  stale.value = false;
  const resume = route.query.resume === "1";
  const language = route.query.language ?? languagePreference();
  busy.value = true;
  failed.value = "";
  step.value = undefined;
  feedback.value = typed.value = "";
  try {
    const result = await catalogue(typeof language === "string" ? language : undefined);
    if (generation !== id) return;
    data.value = result;
    if (resume || route.query.library === "1") {
      const next = resume && result.continuing.find(k => result.topics.some(t => t.key === k && t.remaining));
      languagePreference(result.language);
      await router.replace({ name: "study" });
      if (next && route.name === "study" && !child.value) open({ topic: next });
      return;
    }
    // Older bookmarks omitted the topic when only one sentence bank existed.
    if (sentences.value && !key) {
      const banks = result.topics.filter(t => t.sentence_count);
      await router.replace({ name: "study", query: { language: result.language, topic: banks.length === 1 ? banks[0].key : undefined } });
      return;
    }
    const lesson = result.topics.find(t => t.key === key && t.remaining);
    // Legacy servers expose only direct vocabulary lessons.
    if (lesson && (route.query.view === "vocabulary" ||
        (!route.query.view && lesson.sentence_count === undefined))) {
      busy.value = false;
      await advance(lesson);
    }
  } catch (error) {
    if (generation === id) failed.value = failureMessage(error);
  } finally {
    if (generation === id) busy.value = false;
  }
}
async function refresh() {
  const id = generation;
  try {
    const result = await catalogue(data.value?.language);
    if (id === generation) data.value = result;
  } catch (error) {
    if (id === generation) failed.value = failureMessage(error);
  }
}
async function advance(t: Topic, answer = "", restart = false) {
  if (busy.value) return;
  const id = generation;
  busy.value = true;
  failed.value = "";
  try {
    const token = step.value?.phase === "done" ? undefined : step.value?.token;
    const result = await move(t.key, token, answer, restart, data.value?.language);
    if (id !== generation) return;
    if (token && token !== result.token) {
      draft("lesson." + token, "");
      progressChanged();
    }
    topic.value = t;
    step.value = result;
    typed.value = result.token ? draft("lesson." + result.token) : "";
    feedback.value = result.feedback?.startsWith("Try") ? result.feedback : "";
    if (result.phase === "done") await refresh();
  } catch (error) {
    if (id === generation) failed.value = failureMessage(error);
  } finally {
    if (id === generation) busy.value = false;
  }
  if (id === generation) await focus();
}
function arrows(e: KeyboardEvent) {
  if (
    !["ArrowUp", "ArrowDown"].includes(e.key) ||
    e.target instanceof HTMLInputElement ||
    e.target instanceof HTMLSelectElement
  )
    return;
  const choices = Array.from(panel.value?.querySelectorAll<HTMLButtonElement>("button:enabled") ?? []);
  if (!choices.length) return;
  e.preventDefault();
  const i = choices.indexOf(e.target as HTMLButtonElement);
  choices[(i + (e.key === "ArrowDown" ? 1 : -1) + choices.length) % choices.length]?.focus();
}
watch(() => route.fullPath, async (path, previous) => {
  if (route.name !== "study") return;
  if (previous && child.value) {
    const prior = router.resolve(previous).query;
    if (!prior.view && !prior.topic) libraryScroll = window.scrollY;
  }
  await load();
  await nextTick();
  if (route.fullPath !== path) return;
  if (choosing.value) heading.value?.focus({ preventScroll: true });
  if (!child.value && previous) {
    const target = opener?.isConnected && !opener.matches(":disabled") ? opener : heading.value;
    target?.focus({ preventScroll: true });
    if (document.activeElement === document.body) heading.value?.focus({ preventScroll: true });
  }
  if (!child.value || !entry.value) window.scrollTo(0, child.value ? 0 : libraryScroll);
}, { immediate: true });
</script>

<template>
  <div class="workspace immersion" @keydown.esc="back">
    <header class="heading" :class="{ chooser: choosing }">
      <div>
        <button v-if="choosing" class="text-accent mb-2" @click="home()">← Topic library</button>
        <p v-else class="eyebrow">Immersion · {{ data?.language?.toUpperCase() }}</p>
        <h1 ref="heading" tabindex="-1">{{ reviewing ? (selected ? selected.title + " · Review" : "Review") : selected ? selected.title : data?.ready ? "Topic library" : "Learn" }}</h1>
      </div>
      <nav v-if="!choosing" aria-label="Immersion">
        <button :disabled="busy" :aria-pressed="!reviewing" @click="home()">Learn</button>
        <button :disabled="busy" :aria-pressed="reviewing" @click="home(true)">
          Review {{ (selected?.due ?? data?.due) || "" }}
        </button>
      </nav>
    </header>
    <aside v-if="stale" class="notice" role="status">
      Progress changed in another tab.
      <button :disabled="busy" @click="load">Refresh progress</button>
    </aside>
    <p v-if="failed" role="alert">
      {{ failed }}
      <button ref="retryButton" @click="load">Reload saved progress</button>
    </p>
    <p v-else-if="!data || route.query.resume === '1' || route.query.library === '1'" role="status">Loading lessons…</p>
    <section v-else-if="!data.languages.length" class="practice">
      <h2>No vocabulary installed</h2>
      <p>Ask the administrator to seed vocabulary, then check again.</p>
      <button class="secondary" @click="load">Check again</button>
    </section>
    <template v-else>
      <TopicLibrary v-if="data.ready" v-show="!child" ref="library" :data="data" :busy="busy"
        @open="open({ topic: $event.key })" />
      <button v-if="origin" class="secondary mb-4" @click="home()">Return to {{ origin.title }}</button>
      <p v-if="busy && !step && child" role="status">Loading…</p>
      <TopicModes v-else-if="choosing && selected" :topic="selected" :continuing="data.continuing.includes(selected.key)"
        @choose="choose" />
      <SentencePractice v-else-if="sentences && selected?.sentence_count" :key="route.fullPath"
        :topic="selected" :language="data.language" @prepare="prepare" @review="prepare($event, true)"
        @leave="home()" @refresh="refresh" />
      <section v-else-if="(route.query.topic && (!selected || (!step && !reviewing))) || (basic && data.ready)" class="practice">
        <h2>This lesson is complete or unavailable.</h2>
        <button class="secondary" @click="home()">Go back</button>
      </section>
      <template v-else-if="reviewing || basic">
        <p v-if="data.paused">{{ data.paused }} cards paused for content review. Your history is saved.</p>
        <StudyView v-if="!busy" :key="route.fullPath" :language="data.language" :topic="selected?.key" :mode="reviewing ? 'review' : 'learn'"
          :next-due="data.next_due" @learn="home()" @refresh="refresh"
          @answered="recordAnswer" />
      </template>
      <section v-else-if="!data.ready" class="practice">
        <h2>Most common words</h2>
        <p>Practise new words in frequency order. Topic lessons are unavailable for this vocabulary.</p>
        <p v-if="data.language === 'es'">This edition uses the original Spanish definitions. Some meanings may be inaccurate.</p>
        <button class="primary" @click="open({ view: 'words' })">Study new words</button>
        <button class="secondary" @click="load">Check for topics</button>
      </section>
      <template v-else>
        <aside v-if="(selected?.due ?? data.due) && !dismissed" class="notice">
          {{ selected?.due ?? data.due }} due for review
          <button @click="home(true)">Review now</button>
          <button @click="dismissed = true">Dismiss</button>
        </aside>

        <section v-if="step && topic" ref="panel" class="practice" :aria-busy="busy" @keydown="arrows">
          <div class="steps">
            <span v-for="n in step.size" :key="n" :class="{ filled: n <= step.size - step.remaining }" />
            <small>{{ step.size - step.remaining }} / {{ step.size }} completed</small>
          </div>
          <template v-if="feedback">
            <p class="phase eyebrow" style="color: #ffb8a0">Try again</p>
            <h1>{{ feedback.split(" · ").slice(1).join(" · ") }}</h1>
            <p class="text-muted">You’ll see this word again before moving on.</p>
            <button
              data-first
              class="primary"
              @click="
                feedback = '';
                focus();
              "
            >
              Continue
            </button>
          </template>
          <template v-else-if="step.phase === 'done'">
            <p class="phase eyebrow" style="color: #72e3bd">Practice saved</p>
            <h1>{{ step.size ? "Lesson complete" : "All caught up" }}</h1>
            <p>Completed words are scheduled for review.</p>
            <button
              v-if="step.size && data.topics.some((t) => t.key === topic?.key && t.remaining)"
              data-first
              class="primary"
              :disabled="busy"
              @click="advance(topic)"
            >
              Next lesson
            </button>
            <button class="secondary" @click="home()">Back to topic</button>
          </template>
          <template v-else>
            <p class="eyebrow phase" aria-live="polite">
              {{ step.feedback && !step.feedback.startsWith("Try") ? step.feedback + " · " : "" }}
              {{ titles[step.phase] }}
            </p>
            <h1>{{ step.prompt }}</h1>
            <p class="mb-5 text-muted">{{ step.pos }} {{ step.hint }}</p>
            <template v-if="step.phase === 'study'">
              <p class="answer">{{ step.answer }}</p>
              <button data-first class="primary" :disabled="busy" @click="advance(topic)">Continue</button>
            </template>
            <div v-else-if="step.phase === 'recognise'" class="choices">
              <button
                v-for="(word, i) in step.options"
                :key="word"
                :data-first="i === 0 ? '' : undefined"
                :disabled="busy"
                @click="advance(topic, word)"
              >
                {{ word }}
              </button>
            </div>
            <form v-else @submit.prevent="advance(topic, typed)">
              <SpanishAnswer
                ref="entry"
                v-model="typed"
                label="Spanish answer"
                :language="data.language"
                :disabled="busy"
              />
              <button class="primary" :disabled="busy">{{ typed ? "Check" : "Show me and retry" }}</button>
            </form>
            <div class="footer">
              <button :disabled="busy" @click="home()">Save and leave</button>
              <button :disabled="busy" @click="advance(topic, '', true)">Restart practice</button>
            </div>
          </template>
        </section>
      </template>
    </template>
  </div>
</template>

<style scoped>
nav,
.notice,
.steps,
.footer {
  display: flex;
  align-items: center;
  gap: 10px;
}
nav {
  padding: 5px;
  border: 1px solid #373f66;
  border-radius: 13px;
  background: #1d2444;
}
nav button {
  padding: 10px 30px;
  color: #bfc7e3;
  font-weight: 600;
  border-radius: 9px;
}
nav button[aria-pressed="true"] {
  background: #5143df;
  color: white;
}
.immersion {
  display: flex;
  flex-direction: column;
}
.immersion > .heading.chooser {
  width: min(100%, 860px);
  margin: 0 auto 1rem;
}
.immersion > .heading.chooser > div { margin: 0; }
.immersion > .heading {
  order: -2;
}
.immersion > .notice {
  order: -1;
}
.immersion .practice {
  margin-block: 0;
}
.notice {
  border-radius: 12px;
  background: #242c50;
  margin: 0 0 22px;
  padding: 14px 20px;
  gap: 22px;
}
.notice button {
  color: var(--lavender);
}
.notice button:last-child {
  margin-left: auto;
}
.steps {
  gap: 7px;
  color: var(--dim);
}
.steps span {
  flex: 1;
  height: 6px;
  background: #384366;
  border-radius: 4px;
}
.steps .filled {
  background: #60d4b1;
}
.steps small {
  margin-left: 12px;
}
.phase {
  margin-top: 42px;
}
.answer {
  font: 600 clamp(40px, 4vw, 66px) / 1.2 var(--font-display);
  color: #beb5ff;
  margin: 32px 0;
}
.choices {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin: 35px auto;
  max-width: 580px;
}
.choices button {
  background: #283059;
  padding: 20px;
  border-radius: 12px;
  border: 1px solid #414d7c;
  font-size: 22px;
}
.choices button:hover {
  border-color: #b6adff;
}
.footer {
  margin-top: 36px;
  padding-top: 20px;
  justify-content: space-between;
  color: var(--dim);
  font-size: 14px;
  border-top: 1px solid #374165;
}
.practice > .secondary,
.practice > .primary {
  margin: 16px 6px;
}
</style>
