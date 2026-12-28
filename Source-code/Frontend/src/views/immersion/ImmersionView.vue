<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { catalogue, move, type Catalogue, type Step, type Topic } from "@/lib/api/lessons";
import "../learning.css";
import { useRoute, useRouter } from "vue-router";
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
const basic = computed(() => route.query.view === "words");
const child = computed(() => Boolean(route.query.topic || reviewing.value || basic.value));
let generation = 0;
let libraryScroll = 0;
onBeforeUnmount(() => { generation++; });
const dismissed = ref(false);
const busy = ref(false);
const failed = ref(false);
const feedback = ref("");
const typed = ref("");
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
  const target = { name: "study", query: { language: route.query.language, ...query } };
  if (child.value) void router.replace(target);
  else void router.push(target);
}
function home(review = false) {
  if (review) {
    if (!reviewing.value) open({ view: "review" });
  } else if (child.value) router.back();
}
function back() {
  if (child.value || !library.value) router.back();
  else library.value.back();
}
async function load() {
  const id = ++generation;
  const key = route.query.topic;
  const language = route.query.language;
  busy.value = true;
  failed.value = false;
  step.value = undefined;
  feedback.value = typed.value = "";
  try {
    const result = await catalogue(typeof language === "string" ? language : undefined);
    if (generation !== id) return;
    data.value = result;
    const selected = result.topics.find(t => t.key === key && t.remaining);
    if (selected && !reviewing.value && !basic.value) {
      busy.value = false;
      await advance(selected);
    }
  } catch {
    if (generation === id) failed.value = true;
  } finally {
    if (generation === id) busy.value = false;
  }
}
async function refresh() {
  const id = generation;
  try {
    const result = await catalogue(data.value?.language);
    if (id === generation) data.value = result;
  } catch {
    if (id === generation) failed.value = true;
  }
}
async function advance(t: Topic, answer = "", restart = false) {
  if (busy.value) return;
  const id = generation;
  busy.value = true;
  failed.value = false;
  try {
    const token = step.value?.phase === "done" ? undefined : step.value?.token;
    const result = await move(t.key, token, answer, restart);
    if (id !== generation) return;
    topic.value = t;
    step.value = result;
    typed.value = "";
    feedback.value = result.feedback?.startsWith("Try") ? result.feedback : "";
    if (result.phase === "done") await refresh();
  } catch {
    if (id === generation) failed.value = true;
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
  if (route.fullPath === path) window.scrollTo(0, child.value ? 0 : libraryScroll);
}, { immediate: true });
</script>

<template>
  <div class="workspace immersion" @keydown.esc="back">
    <header class="heading">
      <div>
        <p class="eyebrow">Immersion · {{ data?.language?.toUpperCase() }}</p>
        <h1>{{ reviewing ? "Review" : step ? topic?.title : data?.ready ? "Topic library" : "Learn" }}</h1>
      </div>
      <select v-if="data && data.languages.length > 1 && (!child || reviewing)" aria-label="Study language"
        class="rounded-lg bg-night-surface-raised p-3 text-paper" :value="data.language" :disabled="busy"
        @change="router.replace({ name: 'study', query: { language: ($event.target as HTMLSelectElement).value, view: route.query.view } })">
        <option v-for="code in data.languages" :key="code" :value="code">{{ code.toUpperCase() }}</option>
      </select>
      <nav aria-label="Immersion">
        <button :disabled="busy" :aria-pressed="!reviewing" @click="home()">Learn</button>
        <button :disabled="busy" :aria-pressed="reviewing" @click="home(true)">
          Review {{ data?.due || "" }}
        </button>
      </nav>
    </header>
    <p v-if="failed" role="alert">
      Couldn’t sync. Check your connection and email verification.
      <button @click="load">Reload saved progress</button>
    </p>
    <p v-else-if="!data">Loading lessons…</p>
    <section v-else-if="!data.languages.length" class="practice">
      <h2>No vocabulary installed</h2>
      <p>Ask the administrator to seed vocabulary, then check again.</p>
      <button class="secondary" @click="load">Check again</button>
    </section>
    <template v-else>
      <TopicLibrary v-if="data.ready" v-show="!child" ref="library" :data="data" :busy="busy"
        @open="open({ topic: $event.key })" />
      <p v-if="busy && !step && route.query.topic" role="status">Loading lesson…</p>
      <section v-else-if="(route.query.topic && !step) || (basic && data.ready)" class="practice">
        <h2>This lesson is complete or unavailable.</h2>
        <button class="secondary" @click="home()">Back to Learn</button>
      </section>
      <template v-else-if="reviewing || basic">
        <p v-if="data.paused">{{ data.paused }} cards paused for content review. Your history is saved.</p>
        <StudyView v-if="!busy" :key="route.fullPath" :language="data.language" :mode="reviewing ? 'review' : 'learn'"
          :next-due="data.next_due" @learn="home()" @refresh="refresh"
          @answered="data.due = Math.max(0, data.due - (reviewing ? 1 : 0))" />
      </template>
      <section v-else-if="!data.ready" class="practice">
        <h2>Most common words</h2>
        <p>Practise new words in frequency order. Topic lessons are unavailable for this vocabulary.</p>
        <p v-if="data.language === 'es'">This edition uses the original Spanish definitions. Some meanings may be inaccurate.</p>
        <button class="primary" @click="open({ view: 'words' })">Study new words</button>
        <button class="secondary" @click="load">Check for topics</button>
      </section>
      <template v-else>
        <aside v-if="data.due && !dismissed" class="notice">
          {{ data.due }} due for review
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
            <button class="secondary" @click="home()">Choose a topic</button>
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
                language="es"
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
