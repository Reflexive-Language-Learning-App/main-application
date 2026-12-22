<script setup lang="ts">
import { ref, onBeforeUnmount, onMounted } from "vue";
import { ApiError } from "@/lib/api/client";
import { account, decode, post, retry, transient, remember, recover, forget, payload,
  type Batch, type Begin, type Result, type Pending } from "@/lib/api/arena";
import type { ArenaWord } from "@/lib/arena/types";
import { esWords } from "@/lib/arena";
import { ARENA_CONFIG } from "@/lib/arena/config";
import { summarizeRun, type RunSummary } from "@/lib/arena/results";
import type { FinishedRun } from "@/lib/arena/sprint";

import ArenaDrill from "@/components/arena/ArenaDrill.vue";
import ArenaLobby from "@/components/arena/ArenaLobby.vue";
import ArenaResults from "@/components/arena/ArenaResults.vue";
import ArenaSprint from "@/components/arena/ArenaSprint.vue";
import { useKeyboardMode } from "./useKeyboardMode";

type Phase = "busy" | "error" | "lobby" | "drill" | "sprint" | "results" | "voided";

const phase = ref<Phase>("lobby");
const durationS = ref(ARENA_CONFIG.defaultDurationS);
const keyboardMode = useKeyboardMode();
const summary = ref<RunSummary | null>(null);
const hiddenMs = ref(0);
// Bumped on every start so a new sprint is a brand-new component (fresh state machine).
const sprintKey = ref(0);


// The application route always supplies connected. Standalone mounts retain
// the Stage 2 engine harness. A network failure never selects fixtures.
const props = defineProps<{ connected?: boolean }>();
const ranked = ref(false);
const words = ref<ArenaWord[]>([]);
const exhausted = ref(false);
const message = ref("");
const discrepancy = ref(false);
const login = ref(false);
let session = "";
let owner = "";
let next = 1;
let fetching = false;
let controller = new AbortController();
let pending: Pending | null = null;
let retryAction: () => void = startSprint;

function reset() {
  controller.abort();
  controller = new AbortController();
  fetching = false;
  login.value = false;
  discrepancy.value = false;
}
function lobby() {
  reset();
  phase.value = "lobby";
}
onBeforeUnmount(() => controller.abort());

function fail(error: unknown, again: () => void) {
  login.value = error instanceof ApiError && error.status === 401;
  message.value = login.value ? "Sign in again to continue." :
    error instanceof ApiError && error.code === "EMAIL_NOT_VERIFIED" ? "Verify your email before starting Ranked." :
    error instanceof ApiError && error.status === 410 ? "This sprint has expired." :
    transient(error) ? "Connection interrupted. Please try again." : "This sprint could not be processed.";
  phase.value = "error";
  retryAction = again;
}

async function prepare(start: boolean) {
  reset();
  const { signal } = controller;
  phase.value = "busy";
  message.value = "Connecting to the server…";
  try {
    const id = await retry(() => account(signal), signal);
    signal.throwIfAborted();
    owner = id;
    pending = pending?.owner === owner && pending.expires > Date.now() ? pending : recover(owner);
    if (pending) return save(pending);
    if (!start) return lobby();
    if (ranked.value) durationS.value = 60;
    const batch = await retry(() => post<Batch>("start", {
      mode: ranked.value ? "ranked" : "unranked_timed", language_code: "es", duration_s: durationS.value,
    }, signal), signal, n => { if (n > 1) message.value = "Still trying. Attempt " + n; });
    signal.throwIfAborted();
    session = batch.session_id;
    words.value = decode(batch);
    next = 1;
    exhausted.value = false;
    sprintKey.value++;
    phase.value = "sprint";
  } catch (error) {
    if (!signal.aborted) fail(error, () => prepare(start));
  }
}
onMounted(() => { if (props.connected) void prepare(false); });

function startSprint() {
  if (props.connected) return void prepare(true);
  sprintKey.value++;
  phase.value = "sprint";
}

async function begin() {
  const { signal } = controller;
  try {
    let sent = performance.now();
    const stamp = await retry(() => {
      sent = performance.now();
      return post<Begin>(session + "/begin", {}, signal);
    }, signal);
    signal.throwIfAborted();
    return Math.max(0, Date.parse(stamp.server_now) - Date.parse(stamp.begin_at) + (performance.now() - sent) / 2);
  } catch (error) {
    if (!signal.aborted) fail(error, startSprint);
    return -1;
  }
}
async function refill() {
  if (fetching || exhausted.value) return;
  fetching = true;
  const { signal } = controller;
  try {
    const batch = await retry(() => post<Batch>(session + "/next-batch", { batch_index: next }, signal), signal);
    signal.throwIfAborted();
    if (batch.batch_index !== next || batch.session_id !== session) throw new Error("Unexpected batch");
    words.value.push(...decode(batch));
    exhausted.value = ++next >= 10;
  } catch (error) {
    if (signal.aborted) return;
    if (transient(error)) await new Promise(resolve => setTimeout(resolve, 8000));
    else if (error instanceof ApiError && ["BATCH_LIMIT", "POOL_EXHAUSTED", "PLAY_ENDED"].includes(error.code ?? "")) exhausted.value = true;
    else fail(error, startSprint);
  } finally {
    if (!signal.aborted) fetching = false;
  }
}

async function save(p: Pending) {
  const { signal } = controller;
  phase.value = "busy";
  try {
    const result = await retry(async () => {
      if (await account(signal) !== p.owner || p.expires <= Date.now()) throw new Error("Account changed or pending log expired");
      return post<Result>(p.session + "/submit", p.body, signal);
    }, signal, n => { message.value = "Saving your result… " + n + "/5"; });
    signal.throwIfAborted();
    const local = p.local;
    discrepancy.value = result.mismatches > 0 || result.net_score !== local.netScore ||
      result.solved_units !== local.solvedUnits || result.deleted_units !== local.deletedUnits ||
      result.words_solved !== local.wordsSolved || result.skips !== local.skips;
    summary.value = { ...local, netScore: result.net_score, solvedUnits: result.solved_units,
      deletedUnits: result.deleted_units, accuracy: result.accuracy, skips: result.skips,
      wordsSolved: result.words_solved, secPerWord: result.words_solved ? local.durationS / result.words_solved : null };
    ranked.value = p.ranked;
    durationS.value = local.durationS;
    forget(p);
    pending = null;
    phase.value = "results";
  } catch (error) {
    if (signal.aborted) return;
    const terminal = error instanceof ApiError && error.status !== 401 && !transient(error);
    if (terminal) { forget(p); pending = null; }
    fail(error, terminal ? startSprint : () => prepare(false));
  }
}
function onFinished(run: FinishedRun) {
  if (!props.connected) {
    summary.value = summarizeRun(run, esWords);
    phase.value = "results";
    return;
  }
  reset();
  pending = { owner, session, expires: Date.now() + 86400000, body: payload(run), ranked: ranked.value,
    local: summarizeRun(run, words.value, { ...ARENA_CONFIG, applySkipPenalty: ranked.value }) };
  remember(pending);
  void save(pending);
}
function onVoided(info: { hiddenMs: number }) {
  reset();
  hiddenMs.value = info.hiddenMs;
  phase.value = "voided";
}
</script>

<template>
  <section class="flex flex-1 flex-col">
    <p v-if="discrepancy" role="status">The server adjusted your result after checking your answers.</p>
    <div v-if="phase === 'busy' || phase === 'error'" class="m-auto space-y-4 text-center" role="status">
      <p>{{ message }}</p>
      <div v-if="phase === 'error'" class="flex justify-center gap-4">
        <a v-if="login" href="/auth/login">Sign in</a>
        <button v-else class="text-accent" @click="retryAction()">Try again</button>
        <button @click="lobby">Back to lobby</button>
      </div>
    </div>
    <ArenaLobby
      :connected="connected"
      v-model:ranked="ranked"
      v-if="phase === 'lobby'"
      v-model:duration-s="durationS"
      v-model:keyboard-mode="keyboardMode"
      @start="startSprint"
      @drill="phase = 'drill'"
    />

    <ArenaDrill v-else-if="phase === 'drill'" @exit="phase = 'lobby'" />

    <ArenaSprint
      v-else-if="phase === 'sprint'"
      :key="sprintKey"
      :words="connected ? words : esWords"
      :begin="connected ? begin : undefined"
      :exhausted="exhausted"
      @refill="refill"
      :duration-s="durationS"
      :keyboard-mode="keyboardMode"
      @finished="onFinished"
      @voided="onVoided"
      @quit="lobby"
    />

    <ArenaResults v-else-if="phase === 'results' && summary" :ranked="ranked" :summary="summary" @again="startSprint" @lobby="lobby" />

    <div v-else-if="phase === 'voided'" class="mx-auto flex max-w-xl flex-col items-center gap-4 text-center" data-testid="arena-voided">
      <h1 class="font-display text-2xl font-semibold text-ink">Run voided</h1>
      <p class="text-muted">
        This tab was hidden for {{ (hiddenMs / 1000).toFixed(1) }} s — more than the
        {{ (ARENA_CONFIG.hiddenVoidMs / 1000).toFixed(1) }} s allowed — so the clock can't be trusted and the run was
        discarded. Keep the tab in front while you type.
      </p>
      <div class="flex gap-3">
        <button type="button" class="rounded-md bg-accent px-5 py-2 font-medium text-white hover:bg-accent-strong" data-testid="arena-void-again" @click="startSprint">
          Try again
        </button>
        <button type="button" class="rounded-md border border-line px-4 py-2 text-ink hover:border-accent" data-testid="arena-void-lobby" @click="phase = 'lobby'">
          Back to lobby
        </button>
      </div>
    </div>
  </section>
</template>
