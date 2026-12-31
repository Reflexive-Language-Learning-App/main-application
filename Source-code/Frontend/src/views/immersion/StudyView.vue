<script setup lang="ts">
import { draft, failureMessage, progressChanged } from "@/lib/immersion/continuity";
import { watch, onUnmounted, computed, nextTick, onMounted, ref } from "vue";

import { fetchSession, submitAnswer, type AnswerInput, type AnswerResult, type SessionItem } from "@/lib/api/immersion";
import { ApiError } from "@/lib/api/client";
import { performanceClock } from "@/lib/arena";
import SpanishAnswer from "./SpanishAnswer.vue";

const props = defineProps<{ language?: string; topic?: string; mode?: "learn" | "review"; nextDue?: string | null }>();
const emit = defineEmits<{ learn: []; refresh: []; answered: [] }>();
type Stage = "loading" | "choose" | "study" | "type" | "result" | "done" | "failed" | "conflict";

const items = ref<SessionItem[]>([]);
const index = ref(0);
const stage = ref<Stage>("loading");
const typed = ref("");
const result = ref<AnswerResult | null>(null);
const sending = ref(false);
const sendFailed = ref(false);
const failure = ref("");
const deferred = ref(0);
const cursor = "cursor." + props.mode + "." + props.language + (props.topic ? "." + props.topic : "");
let interrupted = false;
const events = new AbortController();
function background() {
  if (stage.value === "type") interrupted = true;
}
document.addEventListener("visibilitychange", background, { signal: events.signal });
window.addEventListener("pagehide", background, { signal: events.signal });
window.addEventListener("online", () => {
  if (stage.value === "failed") void load();
}, { signal: events.signal });
onUnmounted(() => events.abort());
watch(typed, value => {
  if (stage.value === "type" && item.value) draft("word." + item.value.word_id, value);
}, { flush: "sync" });
const input = ref<InstanceType<typeof SpanishAnswer> | null>(null);
const nextButton = ref<HTMLButtonElement | null>(null);

const item = computed(() => items.value[index.value]);


let shownAt = 0;
let responseMs: number | null = null;
let backspaced = false;
let studied = false;
// Kept until the server accepts it, so a retry reuses the same answer_id.
const pending = ref<AnswerInput | null>(null);

async function load() {
  stage.value = "loading";
  try {
    items.value = props.topic ? await fetchSession(props.language, props.mode, props.topic) : await fetchSession(props.language, props.mode);
    deferred.value = 0;
    // Only restore a cursor the server still includes in the current session.
    const saved = items.value.findIndex(i => i.word_id === draft(cursor));
    if (saved > 0) items.value.unshift(...items.value.splice(saved, 1));
    index.value = 0;
    if (items.value.length) await present();
    else stage.value = "done";
  } catch (error) {
    failure.value = failureMessage(error);
    stage.value = "failed";
  }
}

async function present() {
  draft(cursor, item.value.word_id);
  typed.value = draft("word." + item.value.word_id);
  result.value = null;
  pending.value = null;
  sendFailed.value = false;
  studied = false;
  if (item.value.kind === "new") stage.value = "choose";
  else await startTyping();
}

async function startTyping() {
  responseMs = null;
  interrupted = document.hidden || !!typed.value;
  backspaced = false;
  stage.value = "type";
  await nextTick();
  input.value?.focus();
  shownAt = performanceClock.now();
}

function study() {
  studied = true;
  stage.value = "study";
}

function markStart() {
  if (interrupted || responseMs !== null) return;
  const elapsed = Math.round(performanceClock.now() - shownAt);
  if (elapsed < 0 || elapsed > 600000) interrupted = true;
  else responseMs = elapsed;
}

async function send(skipped: boolean) {
  if (sending.value) return;
  pending.value ??= {
    answer_id: crypto.randomUUID(),
    word_id: item.value.word_id,
    typed: typed.value,
    response_ms: interrupted ? null : responseMs,
    backspaced,
    skipped: skipped || typed.value === "",
    studied,
  };
  sending.value = true;
  sendFailed.value = false;
  try {
    result.value = await submitAnswer(pending.value);
    draft("word." + pending.value.word_id, "");
    if (draft(cursor) === pending.value.word_id) draft(cursor, "");
    progressChanged();
    stage.value = "result";
    emit("answered");
    await nextTick();
    nextButton.value?.focus();
  } catch (error) {
    if (error instanceof ApiError && error.status === 409) {
      stage.value = "conflict";
      return;
    }
    failure.value = failureMessage(error);
    if (error instanceof ApiError && error.status === 422) {
      pending.value = null;
      interrupted = true;
    }
    sendFailed.value = true;
  } finally {
    sending.value = false;
  }
}

async function defer() {
  if (sending.value || !sendFailed.value) return;
  deferred.value++;
  pending.value = null;
  await next();
}
async function next() {
  stage.value = "loading";
  index.value += 1;
  if (index.value < items.value.length) await present();
  else { stage.value = "done"; emit("refresh"); }
}

function when(due: string): string {
  const minutes = Math.max(1, Math.round((Date.parse(due) - Date.now()) / 60000));
  if (minutes < 60) return `in ${minutes} min`;
  if (minutes < 1440) return `in ${Math.round(minutes / 60)} h`;
  const days = Math.round(minutes / 1440);
  return days === 1 ? "tomorrow" : `in ${days} days`;
}

onMounted(load);
</script>

<template>
  <div class="practice">
    <p v-if="stage === 'loading'" class="text-muted">Loading your words…</p>

    <div v-else-if="stage === 'conflict'" role="alert">
      This card is no longer available in this session.
      <button class="secondary" @click="load">Reload session</button>
    </div>
    <div v-else-if="stage === 'failed'" role="alert">
      <p>{{ failure }}</p>
      <button type="button" class="mt-4 text-accent underline" @click="load">Try again</button>
    </div>

    <div v-else-if="stage === 'done'" class="pt-12">
      <p class="eyebrow">{{ language?.toUpperCase() }} · {{ mode === "learn" ? "Learn" : "Review" }}</p>
      <h1 class="font-display text-2xl font-semibold text-ink">
        {{ deferred ? "Session incomplete" : items.length ? "Session finished" : "All caught up" }}
      </h1>
      <p v-if="deferred" role="status">{{ deferred }} unconfirmed. Check again for remaining cards.</p>
      <p v-else-if="mode === 'learn'" class="my-5 text-muted">Check again for more new words.</p>
      <p v-else class="my-5 text-muted">{{ nextDue ? "Next review · " + new Date(nextDue).toLocaleString() : "Check again for due words or pick a topic to learn." }}</p>
      <button class="primary" @click="emit('learn')">Back to Learn</button>
      <button class="secondary ml-2" @click="load(); emit('refresh')">Check again</button>
    </div>

    <template v-else>
      <p class="text-sm text-muted">{{ index + 1 }} of {{ items.length }}</p>
      <h1 class="mt-4 font-display text-3xl font-semibold text-ink">{{ item.prompt }}</h1>
      <p class="text-sm text-muted">{{ item.pos }}<span v-if="item.hint">, {{ item.hint }}</span></p>

      <div v-if="stage === 'choose'" class="mt-6 flex gap-3">
        <button type="button" data-test="know" class="rounded-md bg-accent px-4 py-2 text-white" @click="startTyping">
          I know this one
        </button>
        <button type="button" data-test="show" class="rounded-md border border-accent px-4 py-2 text-accent" @click="study">
          Show me
        </button>
      </div>

      <div v-else-if="stage === 'study'" class="mt-6">
        <p :lang="item.language_code" class="font-display text-4xl text-accent">{{ item.answer }}</p>
        <p v-if="item.reading" class="text-muted">{{ item.reading }}</p>
        <p class="mt-3 text-sm text-muted">Example sentence, audio and image are coming later.</p>
        <button type="button" data-test="hide" class="mt-4 rounded-md bg-accent px-4 py-2 text-white" @click="startTyping">
          Hide it and type
        </button>
      </div>

      <form v-else-if="stage === 'type'" class="mt-6" @submit.prevent="send(false)">
        <SpanishAnswer ref="input" v-model="typed" label="Type your answer" :language="item.language_code"
          :disabled="sending || (sendFailed && !!pending)" @start="markStart" @edited="backspaced = true" />
        <p v-if="sendFailed" role="alert" class="mt-3 text-sm text-danger">
          {{ failure }} {{ pending ? "Save unconfirmed. Retry the same answer or set this card aside." : "You can edit your answer." }}
        </p>
        <div class="mt-4 flex gap-3">
          <button type="submit" class="rounded-md bg-accent px-4 py-2 text-white" :disabled="sending">{{ sendFailed && pending ? "Retry answer" : "Check" }}</button>
          <button v-if="!sendFailed || !pending" type="button" data-test="skip" class="text-muted underline" :disabled="sending" @click="send(true)">
            I don’t know
          </button>
          <button v-if="sendFailed" type="button" class="ml-auto text-muted underline" @click="defer">
            Set aside
          </button>
        </div>
      </form>

      <div v-else-if="result" class="mt-6" aria-live="polite">
        <p :class="result.correct ? 'text-success' : 'text-danger'">
          {{ result.correct ? "Correct" : "Not quite" }}
        </p>
        <p :lang="item.language_code" class="font-display text-3xl">{{ result.answer }}</p>
        <p class="mt-2 text-sm text-muted">Next review {{ when(result.due) }}.</p>
        <button ref="nextButton" type="button" data-test="next" class="mt-4 rounded-md bg-accent px-4 py-2 text-white" @click="next">
          Next word
        </button>
      </div>
    </template>
  </div>
</template>
