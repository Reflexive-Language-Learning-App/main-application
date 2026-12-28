<script setup lang="ts">
import { nextTick, onMounted, ref } from "vue";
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
const reviewing = ref(false);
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
function syncLocation(query: Record<string, string>) {
  if (route.name === "study") void router.replace({ name: "study", query });
}
async function home(review = false) {
  if (busy.value) return;
  busy.value = true;
  failed.value = false;
  step.value = undefined;
  feedback.value = "";
  reviewing.value = review;
  syncLocation(review ? { view: "review" } : {});
  try {
    data.value = await catalogue();
  } catch {
    failed.value = true;
  } finally {
    busy.value = false;
  }
}
async function advance(t: Topic, answer = "", restart = false) {
  if (busy.value) return;
  busy.value = true;
  failed.value = false;
  try {
    const token = step.value?.phase === "done" ? undefined : step.value?.token;
    const result = await move(t.key, token, answer, restart);
    topic.value = t;
    if (!token) syncLocation({ topic: t.key });
    if (result.phase === "done") data.value = await catalogue();
    step.value = result;
    typed.value = "";
    feedback.value = result.feedback?.startsWith("Try") ? result.feedback : "";
  } catch {
    failed.value = true;
  } finally {
    busy.value = false;
  }
  await focus();
}
function back() {
  if (busy.value) return;
  if (step.value || reviewing.value) void home();
  else library.value?.back();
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
onMounted(async () => {
  const key = route.query.topic;
  await home(route.query.view === "review");
  const selected = data.value?.topics.find((t) => t.key === key && t.remaining);
  if (selected && !reviewing.value) await advance(selected);
});
</script>

<template>
  <div class="workspace immersion" @keydown.esc="back">
    <header class="heading">
      <div>
        <p class="eyebrow">Immersion · Spanish</p>
        <h1>{{ reviewing ? "Review" : step ? topic?.title : "Topic library" }}</h1>
      </div>
      <nav aria-label="Immersion">
        <button :disabled="busy" :aria-pressed="!reviewing" @click="home()">Learn</button>
        <button :disabled="busy" :aria-pressed="reviewing" @click="home(true)">
          Review {{ data?.due || "" }}
        </button>
      </nav>
    </header>
    <p v-if="failed" role="alert">
      Couldn’t sync. Check your connection and email verification.
      <button @click="home()">Reload saved progress</button>
    </p>
    <p v-else-if="!data">Loading lessons…</p>
    <p v-else-if="!data.ready">Spanish lessons need the TA-3.5 vocabulary update.</p>
    <template v-else>
      <TopicLibrary v-show="!step && !reviewing" ref="library" :data="data" :busy="busy" @open="advance" />
      <template v-if="reviewing">
        <p v-if="data.paused">{{ data.paused }} cards paused for content review. Your history is saved.</p>
        <StudyView
          :next-due="data.next_due"
          @learn="home()"
          @refresh="home(true)"
          @answered="data.due = Math.max(0, data.due - 1)"
        />
      </template>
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
