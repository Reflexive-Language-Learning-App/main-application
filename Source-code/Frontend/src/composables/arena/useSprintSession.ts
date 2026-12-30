import { ref, onBeforeUnmount, onMounted } from "vue";
import { ApiError } from "@/lib/api/client";
import { account, waitForRetry, decode, post, retry, transient, remember, recover, forget, payload,
  type Batch, type Begin, type Result, type Pending } from "@/lib/api/arena";
import {
  ARENA_CONFIG, esWords, summarizeRun, type ArenaWord, type FinishedRun, type RunSummary,
} from "@/lib/arena";

type Phase = "busy" | "error" | "lobby" | "drill" | "sprint" | "results" | "voided";

/** Own one mounted Arena session and cancel stale requests when it ends. */
export function useSprintSession(connected: boolean) {
  const phase = ref<Phase>("lobby");
  const durationS = ref(ARENA_CONFIG.defaultDurationS);
  const summary = ref<RunSummary | null>(null);
  const hiddenMs = ref(0);
  // Bumped on every start so a new sprint is a brand-new component (fresh state machine).
  const sprintKey = ref(0);

  // The application route always supplies connected. Standalone mounts retain
  // the Stage 2 engine harness. A network failure never selects fixtures.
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
  onMounted(() => { if (connected) void prepare(false); });

  function startSprint() {
    if (connected) return prepare(true);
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
    if (phase.value !== "sprint" || fetching || exhausted.value) return;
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
      if (transient(error)) await waitForRetry(8000, signal).catch(() => undefined);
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
        const id = await account(signal);
        signal.throwIfAborted();
        if (id !== p.owner || p.expires <= Date.now()) throw new Error("Account changed or pending log expired");
        return post<Result>(p.session + "/submit", p.body, signal);
      }, signal, n => { message.value = "Saving your result… " + n + "/5"; });
      signal.throwIfAborted();
      const local = p.local;
      discrepancy.value = result.mismatches > 0 || result.net_score !== local.netScore ||
        result.solved_units !== local.solvedUnits || result.deleted_units !== local.deletedUnits ||
        result.words_solved !== local.wordsSolved || result.skips !== local.skips;
      summary.value = { ...local, netScore: result.net_score, solvedUnits: result.solved_units,
        deletedUnits: result.deleted_units, accuracy: result.accuracy, skips: result.skips,
        // Local timings cannot identify which answers survived a grading disagreement.
        avgSolveMs: result.mismatches || result.words_solved !== local.wordsSolved ? null : local.avgSolveMs,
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
    if (!connected) {
      summary.value = summarizeRun(run, esWords);
      phase.value = "results";
      return;
    }
    reset();
    pending = { owner, session, expires: Date.now() + 86400000, body: payload(run), ranked: ranked.value,
      local: summarizeRun(run, words.value, { ...ARENA_CONFIG, applySkipPenalty: ranked.value }) };
    remember(pending);
    return save(pending);
  }
  function onVoided(info: { hiddenMs: number }) {
    reset();
    hiddenMs.value = info.hiddenMs;
    phase.value = "voided";
  }

  return {
    phase, durationS, summary, hiddenMs, sprintKey, ranked, words, exhausted,
    message, discrepancy, login, lobby, startSprint, begin, refill, onFinished, onVoided,
    retryAction: () => retryAction(),
  };
}
