// Stage 2 sprint state machine, tested with a hand-driven clock (approved tests:
// timer, hidden-tab, skip cooldown, Esc-twice). The machine owns no timers, so
// "advancing time" is just moving the fake clock and calling tick().
import { describe, expect, it } from "vitest";

import { esWords, spanishLayout, type ArenaWord, type KeyInput } from "../../Frontend/src/lib/arena";
import { ARENA_CONFIG } from "../../Frontend/src/lib/arena/config";
import type { Clock } from "../../Frontend/src/lib/arena/clock";
import { createSeededRng } from "../../Frontend/src/lib/arena/shuffle";
import { createSprint, type Sprint } from "../../Frontend/src/lib/arena/sprint";

class FakeClock implements Clock {
  t = 1000; // arbitrary non-zero origin, like performance.now()
  now() {
    return this.t;
  }
  advance(ms: number) {
    this.t += ms;
  }
}

const ACUTE: Record<string, string> = { á: "KeyA", é: "KeyE", í: "KeyI", ó: "KeyO", ú: "KeyU" };
function keysFor(text: string): KeyInput[] {
  const keys: KeyInput[] = [];
  for (const ch of text) {
    if (ch === "ñ") keys.push({ code: "Semicolon" });
    else if (ch === "ü") keys.push({ code: "Quote", shift: true }, { code: "KeyU" });
    else if (ch in ACUTE) keys.push({ code: "Quote" }, { code: ACUTE[ch]! });
    else keys.push({ code: `Key${ch.toUpperCase()}` });
  }
  return keys;
}

function setup(durationS = 30) {
  const clock = new FakeClock();
  const sprint = createSprint({
    words: esWords,
    durationS,
    clock,
    layout: spanishLayout,
    rng: createSeededRng(42),
  });
  return { clock, sprint };
}

/** Counts the countdown down and returns the sprint in its running phase. */
function startRunning(durationS = 30) {
  const ctx = setup(durationS);
  ctx.clock.advance(ARENA_CONFIG.countdownMs);
  ctx.sprint.tick();
  expect(ctx.sprint.phase).toBe("running");
  return ctx;
}

function typeAnswer(sprint: Sprint, word: ArenaWord, answer = word.answer) {
  for (const key of keysFor(answer)) sprint.handleKey(key);
}

describe("countdown", () => {
  it("lasts 3 s, then the clock starts", () => {
    const { clock, sprint } = setup();
    expect(sprint.phase).toBe("countdown");
    expect(sprint.snapshot().countdownRemainingMs).toBe(3000);

    clock.advance(2999);
    sprint.tick();
    expect(sprint.phase).toBe("countdown");
    expect(sprint.snapshot().countdownRemainingMs).toBe(1);

    clock.advance(1);
    sprint.tick();
    expect(sprint.phase).toBe("running");
    expect(sprint.snapshot().remainingMs).toBe(30_000);
  });

  it("typing and Tab are ignored during the countdown", () => {
    const { sprint } = setup();
    const word = sprint.snapshot().word;
    typeAnswer(sprint, word);
    sprint.handleKey({ code: "Tab" });
    const snap = sprint.snapshot();
    expect(snap.phase).toBe("countdown");
    expect(snap.wordsSolved).toBe(0);
    expect(snap.skips).toBe(0);
    expect(snap.buffer).toBe("");
  });

  it("a late tick starts the run at the NOMINAL end of the countdown (no time lost or gained)", () => {
    const { clock, sprint } = setup();
    clock.advance(3500); // the UI tick arrived 500 ms late
    sprint.tick();
    expect(sprint.phase).toBe("running");
    expect(sprint.snapshot().remainingMs).toBe(30_000 - 500);
  });
});

describe("timer is timestamp-based, never tick-counting", () => {
  it("60 s run with irregular and skipped ticks stays exact and ends at exactly 60 s", () => {
    const { clock, sprint } = startRunning(60);
    let elapsed = 0;
    // Wildly uneven gaps, including long stretches with no tick() at all.
    const gaps = [16, 1, 400, 33, 1000, 7, 250, 1999, 5, 2500, 100, 120, 3000];
    let i = 0;
    while (elapsed < 59_000) {
      const gap = Math.min(gaps[i++ % gaps.length]!, 59_999 - elapsed); // stay inside the run
      clock.advance(gap);
      elapsed += gap;
      if (i % 3 !== 0) sprint.tick(); // two of every three ticks "never fire"
      expect(Math.abs(sprint.snapshot().remainingMs - (60_000 - elapsed))).toBeLessThanOrEqual(1);
    }
    expect(sprint.phase).toBe("running");

    clock.advance(60_000 - elapsed - 1);
    sprint.tick();
    expect(sprint.phase).toBe("running"); // 1 ms before the end
    clock.advance(1);
    sprint.tick();
    expect(sprint.phase).toBe("finished"); // exactly at 60 000 ms
  });

  it("measures 60 s to within 0 ms where a 1-per-second tick counter would be 3 s off", () => {
    // Model of the flawed design: every 1000 ms tick actually arrives 1050 ms apart.
    const tickCounterAfter60Ticks = 60 * 1050;
    expect(tickCounterAfter60Ticks - 60_000).toBe(3000); // the drift we must not have

    const { clock, sprint } = startRunning(60);
    for (let n = 0; n < 60; n++) {
      clock.advance(1050);
      sprint.tick();
    }
    // 63 s of real time have passed; the timestamp clock knows the run ended at 60 s.
    expect(sprint.phase).toBe("finished");
  });

  it("a key arriving after the nominal end is not counted", () => {
    const { clock, sprint } = startRunning(30);
    clock.advance(30_000 + 1);
    const word = sprint.snapshot().word;
    typeAnswer(sprint, word); // no tick() before the keys: handleKey settles the phase itself
    expect(sprint.phase).toBe("finished");
    expect(sprint.run!.words.filter((w) => w.outcome === "solved")).toHaveLength(0);
  });
});

describe("hidden tab", () => {
  it("a brief background (1.0 s) does not void the run and loses no time", () => {
    const { clock, sprint } = startRunning(60);
    clock.advance(10_000);
    sprint.tick();
    sprint.setHidden(true);
    clock.advance(1000); // throttled timers: NO ticks while hidden
    sprint.setHidden(false);

    expect(sprint.phase).toBe("running");
    expect(sprint.snapshot().hiddenMs).toBe(1000);
    expect(sprint.snapshot().remainingMs).toBe(60_000 - 11_000); // wall-clock exact

    clock.advance(49_000);
    sprint.tick();
    expect(sprint.phase).toBe("finished"); // and the run still ends on time
  });

  it("hidden for exactly 1.5 s is allowed — the rule is 'more than'", () => {
    const { clock, sprint } = startRunning();
    sprint.setHidden(true);
    clock.advance(1500);
    sprint.setHidden(false);
    expect(sprint.phase).toBe("running");
  });

  it("hidden for more than 1.5 s IN TOTAL (two short absences) voids the run", () => {
    const { clock, sprint } = startRunning();
    sprint.setHidden(true);
    clock.advance(800);
    sprint.setHidden(false);
    expect(sprint.phase).toBe("running");
    clock.advance(2000);
    sprint.setHidden(true);
    clock.advance(701); // 800 + 701 = 1501 ms
    sprint.setHidden(false);
    expect(sprint.phase).toBe("voided");
    expect(sprint.voided!.hiddenMs).toBe(1501);
    expect(sprint.run).toBeNull();
  });

  it("is voided by a tick while still hidden, without waiting for the tab to return", () => {
    const { clock, sprint } = startRunning();
    sprint.setHidden(true);
    clock.advance(1600);
    sprint.tick();
    expect(sprint.phase).toBe("voided");
  });

  it("time hidden after the run's nominal end never counts against it", () => {
    const { clock, sprint } = startRunning(30);
    clock.advance(29_500);
    sprint.tick();
    sprint.setHidden(true); // 0.5 s before the end...
    clock.advance(10_000); // ...and the user stays away for 10 s
    sprint.tick();
    expect(sprint.phase).toBe("finished"); // only 0.5 s of the absence was inside the run
  });

  it("hidden during the countdown restarts the countdown when the tab returns", () => {
    const { clock, sprint } = setup();
    clock.advance(1000);
    sprint.tick();
    sprint.setHidden(true);
    clock.advance(4000); // far longer than the countdown, tab hidden the whole time
    sprint.tick();
    expect(sprint.phase).toBe("countdown"); // never started behind the user's back
    expect(sprint.snapshot().countdownRemainingMs).toBe(3000);

    sprint.setHidden(false);
    expect(sprint.snapshot().countdownRemainingMs).toBe(3000);
    clock.advance(2999);
    sprint.tick();
    expect(sprint.phase).toBe("countdown");
    clock.advance(1);
    sprint.tick();
    expect(sprint.phase).toBe("running");
    expect(sprint.snapshot().hiddenMs).toBe(0); // countdown absence is not charged to the run
  });
});

describe("auto-advance", () => {
  it("changes the word the instant the buffer matches, and logs what was typed", () => {
    const { sprint } = startRunning();
    const first = sprint.snapshot().word;
    const keys = keysFor(first.answer);
    for (const key of keys.slice(0, -1)) sprint.handleKey(key);
    expect(sprint.snapshot().word.id).toBe(first.id); // one key short: still the same word

    sprint.handleKey(keys.at(-1)!);
    const snap = sprint.snapshot();
    expect(snap.word.id).not.toBe(first.id);
    expect(snap.buffer).toBe("");
    expect(snap.wordsSolved).toBe(1);
  });

  /** Skips (respecting the cooldown) until `target` is the current word. */
  function bringUp(ctx: ReturnType<typeof startRunning>, target: ArenaWord) {
    let guard = 0;
    while (ctx.sprint.snapshot().word.id !== target.id && guard++ < 500) {
      ctx.sprint.handleKey({ code: "Tab" });
      ctx.clock.advance(ARENA_CONFIG.skipCooldownMs);
    }
    expect(ctx.sprint.snapshot().word.id).toBe(target.id);
  }

  /** Ends the run and returns the logged entry for a solved word. */
  function solvedEntry(ctx: ReturnType<typeof startRunning>, id: string) {
    ctx.clock.advance(120_000);
    ctx.sprint.tick();
    return ctx.sprint.run!.words.find((x) => x.wordId === id && x.outcome === "solved")!;
  }

  it("a stray accent costs 1 and backspacing a plain letter costs 1", () => {
    const ctx = startRunning(60);
    const cafe = esWords.find((x) => x.answer === "café")!;
    bringUp(ctx, cafe);

    ctx.sprint.handleKey({ code: "Quote" }); // arm acute
    ctx.sprint.handleKey({ code: "KeyX" }); // x doesn't match: accent dropped (1 unit), x typed
    ctx.sprint.handleKey({ code: "Backspace" }); // delete x (1 unit)
    typeAnswer(ctx.sprint, cafe);

    const entry = solvedEntry(ctx, cafe.id);
    expect(entry.deletedUnits).toBe(2);
    expect(entry.typedAnswer).toBe("café");
  });

  it("backspacing over an accented vowel costs 2 units", () => {
    const ctx = startRunning(60);
    const cafe = esWords.find((x) => x.answer === "café")!;
    bringUp(ctx, cafe);

    ctx.sprint.handleKey({ code: "KeyC" });
    ctx.sprint.handleKey({ code: "Quote" });
    ctx.sprint.handleKey({ code: "KeyA" }); // "cá"
    ctx.sprint.handleKey({ code: "Backspace" }); // removes á: 2 units
    for (const code of ["KeyA", "KeyF"]) ctx.sprint.handleKey({ code });
    ctx.sprint.handleKey({ code: "Quote" });
    ctx.sprint.handleKey({ code: "KeyE" }); // "café" -> solved

    const entry = solvedEntry(ctx, cafe.id);
    expect(entry.deletedUnits).toBe(2);
  });
});

describe("Tab skip", () => {
  it("skips to a new word and ignores held-key repeats", () => {
    const { sprint } = startRunning();
    const first = sprint.snapshot().word;
    sprint.handleKey({ code: "Tab", repeat: true });
    expect(sprint.snapshot().skips).toBe(0);
    expect(sprint.snapshot().word.id).toBe(first.id);

    sprint.handleKey({ code: "Tab" });
    expect(sprint.snapshot().skips).toBe(1);
    expect(sprint.snapshot().word.id).not.toBe(first.id);
  });

  it("has a 250 ms cooldown: a second Tab at 249 ms is ignored, at 250 ms is accepted", () => {
    const { clock, sprint } = startRunning();
    sprint.handleKey({ code: "Tab" });
    expect(sprint.snapshot().skips).toBe(1);

    clock.advance(249);
    sprint.handleKey({ code: "Tab" });
    expect(sprint.snapshot().skips).toBe(1);

    clock.advance(1);
    sprint.handleKey({ code: "Tab" });
    expect(sprint.snapshot().skips).toBe(2);
  });

  it("the cooldown runs from the last ACCEPTED skip, not from ignored presses", () => {
    const { clock, sprint } = startRunning();
    sprint.handleKey({ code: "Tab" }); // t0 accepted
    clock.advance(200);
    sprint.handleKey({ code: "Tab" }); // ignored (200 < 250)
    clock.advance(100); // t0 + 300: if ignored presses reset the cooldown this would be refused
    sprint.handleKey({ code: "Tab" });
    expect(sprint.snapshot().skips).toBe(2);
  });

  it("a skipped word is logged as skipped with no typed answer", () => {
    const { clock, sprint } = startRunning(30);
    const first = sprint.snapshot().word;
    sprint.handleKey({ code: "Tab" });
    clock.advance(30_000);
    sprint.tick();
    const entry = sprint.run!.words[0]!;
    expect(entry).toMatchObject({
      wordId: first.id,
      outcome: "skipped",
      typedAnswer: "",
      canonicalEffortUnits: first.effort_units,
    });
  });
});

describe("Esc twice to quit", () => {
  it("first Esc arms a 2 s banner; typing and the clock keep running underneath", () => {
    const { clock, sprint } = startRunning();
    expect(sprint.snapshot().quitBannerVisible).toBe(false);
    sprint.handleKey({ code: "Escape" });
    expect(sprint.snapshot().quitBannerVisible).toBe(true);
    expect(sprint.phase).toBe("running");

    clock.advance(500);
    const word = sprint.snapshot().word;
    typeAnswer(sprint, word); // still typing while the banner is up
    expect(sprint.snapshot().wordsSolved).toBe(1);
    expect(sprint.snapshot().remainingMs).toBe(30_000 - 500); // no pause
    expect(sprint.snapshot().quitBannerVisible).toBe(true);
  });

  it("a second Esc inside the window quits with no result", () => {
    const { clock, sprint } = startRunning();
    sprint.handleKey({ code: "Escape" });
    clock.advance(1999);
    sprint.handleKey({ code: "Escape" });
    expect(sprint.phase).toBe("quit");
    expect(sprint.run).toBeNull();
    expect(sprint.voided).toBeNull();
  });

  it("the banner disappears after 2 s, and a later Esc just arms it again", () => {
    const { clock, sprint } = startRunning();
    sprint.handleKey({ code: "Escape" });
    clock.advance(2000);
    expect(sprint.snapshot().quitBannerVisible).toBe(false);
    sprint.handleKey({ code: "Escape" });
    expect(sprint.phase).toBe("running");
    expect(sprint.snapshot().quitBannerVisible).toBe(true);
  });

  it("holding Esc (key repeats) counts as ONE press and never quits", () => {
    const { clock, sprint } = startRunning();
    sprint.handleKey({ code: "Escape" });
    for (let i = 0; i < 40; i++) {
      clock.advance(30);
      sprint.handleKey({ code: "Escape", repeat: true });
    }
    expect(sprint.phase).toBe("running");
    expect(sprint.snapshot().quitBannerVisible).toBe(true);
  });

  it("works during the countdown too", () => {
    const { clock, sprint } = setup();
    sprint.handleKey({ code: "Escape" });
    clock.advance(300);
    sprint.handleKey({ code: "Escape" });
    expect(sprint.phase).toBe("quit");
  });

  it("an ignored key never disturbs the banner", () => {
    const { clock, sprint } = startRunning();
    sprint.handleKey({ code: "Escape" });
    clock.advance(1000);
    sprint.handleKey({ code: "Digit1" });
    sprint.handleKey({ code: "Space" });
    expect(sprint.snapshot().quitBannerVisible).toBe(true);
    clock.advance(500);
    sprint.handleKey({ code: "Escape" });
    expect(sprint.phase).toBe("quit");
  });
});

describe("end of run", () => {
  it("a half-typed last word is logged 'unfinished' with its deletions (never scored)", () => {
    const { clock, sprint } = startRunning(30);
    const word = sprint.snapshot().word;
    sprint.handleKey({ code: `Key${word.answer[0]!.toUpperCase()}` });
    sprint.handleKey({ code: "Backspace" }); // 1 deleted unit on the unfinished word
    sprint.handleKey({ code: `Key${word.answer[0]!.toUpperCase()}` });
    clock.advance(30_000);
    sprint.tick();
    const last = sprint.run!.words.at(-1)!;
    expect(last).toMatchObject({ wordId: word.id, outcome: "unfinished", deletedUnits: 1, typedAnswer: "" });
  });

  it("after the end, further keys and visibility changes change nothing", () => {
    const { clock, sprint } = startRunning(30);
    clock.advance(30_000);
    sprint.tick();
    const run = sprint.run;
    sprint.handleKey({ code: "KeyA" });
    sprint.handleKey({ code: "Escape" });
    sprint.setHidden(true);
    expect(sprint.phase).toBe("finished");
    expect(sprint.run).toBe(run);
  });

  it("a full 30 s and a full 60 s sprint each play start to finish", () => {
    for (const durationS of ARENA_CONFIG.durationsS) {
      const { clock, sprint } = startRunning(durationS);
      let t = 0;
      while (t < durationS * 1000 - 100) {
        const word = sprint.snapshot().word;
        for (const key of keysFor(word.answer)) {
          clock.advance(100);
          t += 100;
          if (t >= durationS * 1000) break;
          sprint.handleKey(key);
        }
      }
      clock.advance(durationS * 1000);
      sprint.tick();
      expect(sprint.phase).toBe("finished");
      expect(sprint.run!.durationMs).toBe(durationS * 1000);
      expect(sprint.run!.words.filter((w) => w.outcome === "solved").length).toBeGreaterThan(0);
    }
  });
});
