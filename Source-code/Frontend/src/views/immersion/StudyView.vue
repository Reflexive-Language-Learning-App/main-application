<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";

import { fetchSession, submitAnswer, type AnswerInput, type AnswerResult, type SessionItem } from "@/lib/api/immersion";
import { performanceClock } from "@/lib/arena/clock";
import { specialCharacters } from "@/lib/immersion/languages";

type Stage = "loading" | "choose" | "study" | "type" | "result" | "done" | "failed";

const items = ref<SessionItem[]>([]);
const index = ref(0);
const stage = ref<Stage>("loading");
const typed = ref("");
const result = ref<AnswerResult | null>(null);
const sending = ref(false);
const sendFailed = ref(false);
const input = ref<HTMLInputElement | null>(null);
const nextButton = ref<HTMLButtonElement | null>(null);

const item = computed(() => items.value[index.value]);
const extraLetters = computed(() => specialCharacters(item.value?.language_code));

let shownAt = 0;
let responseMs: number | null = null;
let backspaced = false;
let studied = false;
// Kept until the server accepts it, so a retry reuses the same answer_id.
let pending: AnswerInput | null = null;

async function load() {
  stage.value = "loading";
  try {
    items.value = await fetchSession();
    index.value = 0;
    if (items.value.length) await present();
    else stage.value = "done";
  } catch {
    stage.value = "failed";
  }
}

async function present() {
  typed.value = "";
  result.value = null;
  pending = null;
  sendFailed.value = false;
  studied = false;
  if (item.value.kind === "new") stage.value = "choose";
  else await startTyping();
}

async function startTyping() {
  responseMs = null;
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
  responseMs ??= Math.round(performanceClock.now() - shownAt);
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === "Backspace" || event.key === "Delete") backspaced = true;
  else if (event.key.length === 1 || event.key === "Dead") markStart();
}

function addAccent(letter: string) {
  markStart();
  typed.value += letter;
  input.value?.focus();
}

async function send(skipped: boolean) {
  if (sending.value) return;
  pending ??= {
    answer_id: crypto.randomUUID(),
    word_id: item.value.word_id,
    typed: typed.value,
    response_ms: responseMs,
    backspaced,
    skipped: skipped || typed.value === "",
    studied,
  };
  sending.value = true;
  sendFailed.value = false;
  try {
    result.value = await submitAnswer(pending);
    stage.value = "result";
    await nextTick();
    nextButton.value?.focus();
  } catch {
    sendFailed.value = true;
  } finally {
    sending.value = false;
  }
}

async function next() {
  index.value += 1;
  if (index.value < items.value.length) await present();
  else stage.value = "done";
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
  <div class="mx-auto max-w-xl rounded-xl border border-line bg-surface p-6">
    <p v-if="stage === 'loading'" class="text-muted">Loading your words…</p>

    <div v-else-if="stage === 'failed'" role="alert">
      <p>Your session didn’t load. Check your connection and that your email is verified.</p>
      <button type="button" class="mt-4 text-accent underline" @click="load">Try again</button>
    </div>

    <div v-else-if="stage === 'done'">
      <h1 class="font-display text-2xl font-semibold text-ink">
        {{ items.length ? "Session finished" : "Nothing to study right now" }}
      </h1>
      <button type="button" class="mt-4 text-accent underline" @click="load">Check for more words</button>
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
        <input
          ref="input" v-model="typed" aria-label="Type your answer" :lang="item.language_code"
          class="w-full rounded-md border border-line px-3 py-2 font-mono text-xl"
          autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="100"
          :disabled="sending || sendFailed"
          @keydown="onKeydown" @input="markStart"
        />
        <div class="mt-2 flex gap-1">
          <button
            v-for="letter in extraLetters" :key="letter" type="button"
            class="rounded border border-line px-3 py-1" :disabled="sending || sendFailed"
            @click="addAccent(letter)"
          >{{ letter }}</button>
        </div>
        <p v-if="sendFailed" role="alert" class="mt-3 text-sm text-danger">
          That answer didn’t save. Press Check to send it again.
        </p>
        <div class="mt-4 flex gap-3">
          <button type="submit" class="rounded-md bg-accent px-4 py-2 text-white" :disabled="sending">Check</button>
          <button type="button" data-test="skip" class="text-muted underline" :disabled="sending" @click="send(true)">
            I don’t know
          </button>
          <button v-if="sendFailed" type="button" class="ml-auto text-muted underline" @click="next">
            Move on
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
