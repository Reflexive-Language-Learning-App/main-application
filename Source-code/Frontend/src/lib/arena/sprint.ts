import { ARENA_CONFIG, type ArenaConfig } from "./config";
import type { Clock } from "./clock";
import { isCorrect } from "./grading";
import { createInputEngine } from "./input-engine";
import { createWordQueue, type Rng } from "./shuffle";
import type { ArenaWord, KeyInput, Layout, PendingAccent, ScoredWord } from "./types";

// The sprint loop as a pure state machine (ladder §4). It owns NO timers: every
// public call reads the injected Clock, so time is always `now - startTimestamp`.
// That is what keeps the clock honest — a late or throttled UI tick can make one
// redraw stale but can never lose or invent time (tick-counting would drift).

export type SprintPhase = "countdown" | "running" | "finished" | "voided" | "quit";

export interface FinishedRun {
  /** One entry per word touched, in order. The last may be "unfinished". */
  words: ScoredWord[];
  durationMs: number;
}

export interface SprintSnapshot {
  phase: SprintPhase;
  durationMs: number;
  /** Time left in the countdown (full length while a hidden-tab restart is pending). */
  countdownRemainingMs: number;
  /** Time left in the sprint, from timestamps. Equals durationMs before it starts. */
  remainingMs: number;
  word: ArenaWord;
  buffer: string;
  pendingAccent: PendingAccent;
  wordsSolved: number;
  skips: number;
  quitBannerVisible: boolean;
  /** Total time the page has been hidden during the run so far. */
  hiddenMs: number;
}

export interface Sprint {
  acknowledge(elapsedMs: number): void;
  remainingWords(): number;
  readonly phase: SprintPhase;
  /** Re-reads the clock and advances phases (countdown → running → finished / voided). */
  tick(): void;
  handleKey(key: KeyInput): void;
  /** Report `visibilitychange`: true when the page became hidden. */
  setHidden(hidden: boolean): void;
  snapshot(): SprintSnapshot;
  /** Set once phase is "finished". */
  readonly run: FinishedRun | null;
  /** Set once phase is "voided". */
  readonly voided: { hiddenMs: number } | null;
}

export interface SprintOptions {
  words: readonly ArenaWord[];
  durationS: number;
  clock: Clock;
  layout: Layout;
  config?: ArenaConfig;
  rng?: Rng;
  issued?: boolean;
}

export function createSprint(options: SprintOptions): Sprint {
  const { clock, layout } = options;
  const config = options.config ?? ARENA_CONFIG;
  const durationMs = options.durationS * 1000;
  const engine = createInputEngine(layout);
  const queue = options.issued ? null : createWordQueue(options.words, options.rng);
  let index = 0;
  let shownAt = 0;
  let waiting = false;

  let phase: SprintPhase = "countdown";
  let countdownStart = clock.now();
  let runStart = 0;

  // Hidden-tab accounting. `hiddenSince` is set while the page is hidden during the
  // run; `hiddenTotal` accumulates completed hidden intervals. A tab hidden during the
  // countdown simply restarts the countdown when it returns (see setHidden).
  let hiddenSince: number | null = null;
  let hiddenTotal = 0;
  let hiddenInCountdown = false;

  let word = queue ? queue.next() : options.words[0]!;
  const log: ScoredWord[] = [];
  let solved = 0;
  let skips = 0;
  let lastSkipAt: number | null = null;
  let bannerUntil = Number.NEGATIVE_INFINITY;
  let run: FinishedRun | null = null;
  let voided: { hiddenMs: number } | null = null;

  const isActive = () => phase === "countdown" || phase === "running";
  const runEnd = () => runStart + durationMs;

  function hiddenSoFar(now: number): number {
    // Time hidden after the nominal end of the run never counts against it.
    const until = Math.min(now, runEnd());
    return hiddenTotal + (hiddenSince !== null ? Math.max(0, until - hiddenSince) : 0);
  }

  function voidRun(hiddenMs: number): void {
    phase = "voided";
    voided = { hiddenMs };
  }

  function advanceWord(): void {
    engine.reset();
    shownAt = clock.now();
    if (queue) word = queue.next();
    else {
      index++;
      waiting = !options.words[index];
      if (!waiting) word = options.words[index]!;
    }
  }

  function finish(): void {
    // A half-typed word at the end is ignored entirely (proposal §5.4); it is logged
    // as "unfinished" so its deletions are recorded but never scored.
    if (!waiting) log.push({
      wordId: word.id,
      outcome: "unfinished",
      typedAnswer: "",
      deletedUnits: engine.deletedUnits,
      canonicalEffortUnits: word.effort_units,
    });
    phase = "finished";
    run = { words: [...log], durationMs };
  }

  function tick(): void {
    const now = clock.now();

    if (phase === "countdown") {
      if (hiddenInCountdown) return; // wait for the tab to return, then restart
      if (now - countdownStart < config.countdownMs) return;
      if (options.issued) return;
      phase = "running";
      // Start at the NOMINAL end of the countdown, not at whenever this tick ran,
      // so a late tick cannot shorten or lengthen the sprint.
      runStart = countdownStart + config.countdownMs;
    }

    if (phase === "running") {
      if (waiting && options.words[index]) {
        word = options.words[index]!;
        waiting = false;
        shownAt = now;
      }
      const hidden = hiddenSoFar(now);
      if (hidden > config.hiddenVoidMs) {
        voidRun(hidden);
        return;
      }
      if (now - runStart >= durationMs) finish();
    }
  }

  function handleKey(key: KeyInput): void {
    tick();
    if (!isActive()) return;
    const now = clock.now();

    // Esc twice to quit. Held-key repeats are ignored, so holding Esc is one press.
    if (key.code === "Escape") {
      if (key.repeat) return;
      if (now < bannerUntil) {
        phase = "quit";
      } else {
        bannerUntil = now + config.quitBannerMs;
      }
      return;
    }

    if (phase !== "running" || waiting) return; // typing and skipping only count once the clock runs

    if (key.code === "Tab") {
      if (key.repeat) return;
      if (lastSkipAt !== null && now - lastSkipAt < config.skipCooldownMs) return;
      lastSkipAt = now;
      skips += 1;
      log.push({
        ...(options.issued ? { reactionMs: Math.max(0, Math.floor(now - shownAt)) } : {}),
        wordId: word.id,
        outcome: "skipped",
        typedAnswer: options.issued ? engine.buffer : "",
        deletedUnits: engine.deletedUnits,
        canonicalEffortUnits: word.effort_units,
      });
      advanceWord();
      return;
    }

    engine.handleKey(key);
    if (isCorrect(engine.buffer, word.accepted_answers)) {
      // Auto-advance: 0 ms, the instant the buffer matches an accepted answer.
      solved += 1;
      log.push({
        ...(options.issued ? { reactionMs: Math.max(0, Math.floor(now - shownAt)) } : {}),
        wordId: word.id,
        outcome: "solved",
        typedAnswer: engine.buffer,
        deletedUnits: engine.deletedUnits,
        canonicalEffortUnits: word.effort_units,
      });
      advanceWord();
    }
  }

  function setHidden(hidden: boolean): void {
    tick();
    if (!isActive()) return;
    const now = clock.now();

    if (hidden) {
      if (phase === "countdown") hiddenInCountdown = true;
      else if (hiddenSince === null) hiddenSince = now;
      return;
    }

    if (phase === "countdown") {
      if (hiddenInCountdown) {
        hiddenInCountdown = false;
        countdownStart = now; // the countdown restarts from the full length
      }
      return;
    }
    if (hiddenSince !== null) {
      hiddenTotal += Math.max(0, Math.min(now, runEnd()) - hiddenSince);
      hiddenSince = null;
      if (hiddenTotal > config.hiddenVoidMs) voidRun(hiddenTotal);
    }
  }

  function snapshot(): SprintSnapshot {
    const now = clock.now();
    const running = phase === "running";
    return {
      phase,
      durationMs,
      countdownRemainingMs:
        phase === "countdown"
          ? hiddenInCountdown
            ? config.countdownMs
            : Math.max(0, config.countdownMs - (now - countdownStart))
          : 0,
      remainingMs: running
        ? Math.min(durationMs, Math.max(0, durationMs - (now - runStart)))
        : phase === "countdown"
          ? durationMs
          : 0,
      word,
      buffer: engine.buffer,
      pendingAccent: engine.pendingAccent,
      wordsSolved: solved,
      skips,
      quitBannerVisible: isActive() && now < bannerUntil,
      hiddenMs: running ? hiddenSoFar(now) : voided ? voided.hiddenMs : hiddenTotal,
    };
  }

  return {
    remainingWords: () => options.words.length - index,
    acknowledge(elapsedMs) {
      if (phase !== "countdown" || !options.issued) return;
      phase = "running";
      shownAt = clock.now();
      runStart = shownAt - elapsedMs;
      if (hiddenInCountdown) hiddenSince = shownAt;
      tick();
    },
    get phase() {
      return phase;
    },
    tick,
    handleKey,
    setHidden,
    snapshot,
    get run() {
      return run;
    },
    get voided() {
      return voided;
    },
  };
}
