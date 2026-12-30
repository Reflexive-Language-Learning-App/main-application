// Stage 2 UI tests: the real components mounted in jsdom, driven by synthetic
// `keydown` events on window and vitest fake timers (which also fake performance.now,
// the production clock). Word order is made predictable by seeding Math.random.
import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";

import { effortUnits, esWords, spanishLayout, type ArenaWord, type KeyInput } from "../../Frontend/src/lib/arena";
import { ARENA_CONFIG } from "../../Frontend/src/lib/arena/config";
import { createSeededRng, createWordQueue } from "../../Frontend/src/lib/arena/shuffle";
import ArenaKeyboard from "../../Frontend/src/components/arena/ArenaKeyboard.vue";
import ArenaDrill from "../../Frontend/src/components/arena/ArenaDrill.vue";
import ArenaView from "../../Frontend/src/views/arena/ArenaView.vue";

const SEED = 20260615;
const TICK = ARENA_CONFIG.uiTickMs;

// ── helpers ──────────────────────────────────────────────────────────────────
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
/** The shortest accepted answer can never be matched early by a shorter accepted one. */
const shortest = (w: ArenaWord) => [...w.accepted_answers].sort((a, b) => effortUnits(a, "es") - effortUnits(b, "es"))[0]!;

function press(code: string, init: KeyboardEventInit = {}): KeyboardEvent {
  const e = new KeyboardEvent("keydown", { code, bubbles: true, cancelable: true, ...init });
  window.dispatchEvent(e);
  return e;
}
function typeText(text: string) {
  for (const k of keysFor(text)) press(k.code, { shiftKey: !!k.shift });
}
function setVisibility(state: "visible" | "hidden") {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => state });
  document.dispatchEvent(new Event("visibilitychange"));
}

let wrapper: VueWrapper | null = null;
const tid = (id: string) => wrapper!.find(`[data-testid="${id}"]`);
const has = (id: string) => tid(id).exists();
const text = (id: string) => tid(id).text();

/** Predicts the word order the (seeded) sprint will use. */
function predictedQueue() {
  return createWordQueue(esWords, createSeededRng(SEED));
}

async function advance(ms: number) {
  await vi.advanceTimersByTimeAsync(ms);
  await nextTick();
}

async function mountView() {
  wrapper = mount(ArenaView, { attachTo: document.body });
  await flushPromises();
}
/** Click Start, wait out the 3 s countdown, land in the running phase. */
async function startAndRun(durationS?: 30 | 60) {
  await mountView();
  if (durationS) await tid(`arena-duration-${durationS}`).setValue(true);
  await tid("arena-start").trigger("click");
  expect(has("arena-countdown")).toBe(true);
  await advance(ARENA_CONFIG.countdownMs);
  expect(has("arena-countdown")).toBe(false);
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "performance", "Date"] });
  vi.spyOn(Math, "random").mockImplementation(createSeededRng(SEED));
  localStorage.clear();
});
afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  setVisibility("visible");
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

// ── lobby & persistence ──────────────────────────────────────────────────────
describe("lobby", () => {
  it("shows Spanish, Unranked Timed, 30s/60s, keyboard modes, and a derived cheat-sheet", async () => {
    await mountView();
    expect(text("arena-language")).toBe("Spanish");
    expect(text("arena-mode")).toBe("Unranked Timed");
    expect(has("arena-duration-30") && has("arena-duration-60")).toBe(true);
    for (const m of ["beginner", "compact", "hidden"]) expect(has(`arena-kbmode-${m}`)).toBe(true);
    const groups = tid("arena-cheatsheet").findAll("li");
    expect(groups.map(group => group.findAll("kbd").map(key => key.text()))).toEqual([
      [";"], ["'", "A", "E", "I", "O", "U"], ["Shift", "'", "U"],
    ]);
    await tid("arena-kbmode-compact").setValue(true);
    expect(has("arena-keyboard-hint")).toBe(false);
    const sheet = text("arena-cheatsheet");
    for (const ch of "ñáéíóúü") expect(sheet).toContain(ch);
    expect(sheet).toContain("Shift + '"); // ü
  });

  it("the Start button reflects the chosen length", async () => {
    await mountView();
    expect(text("arena-start")).toBe("Start 30s sprint");
    await tid("arena-duration-60").setValue(true);
    expect(text("arena-start")).toBe("Start 60s sprint");
  });

  it("Beginner is the default keyboard mode", async () => {
    await mountView();
    expect((tid("arena-kbmode-beginner").element as HTMLInputElement).checked).toBe(true);
  });
});

describe("keyboard mode persistence (the only thing Arena stores)", () => {
  it("is remembered under arena.keyboardMode across a remount", async () => {
    await mountView();
    await tid("arena-kbmode-compact").setValue(true);
    await nextTick();
    expect(localStorage.getItem("arena.keyboardMode")).toBe("compact");

    wrapper!.unmount();
    await mountView();
    expect((tid("arena-kbmode-compact").element as HTMLInputElement).checked).toBe(true);
  });

  it("ignores a corrupt stored value", async () => {
    localStorage.setItem("arena.keyboardMode", "<script>");
    await mountView();
    expect((tid("arena-kbmode-beginner").element as HTMLInputElement).checked).toBe(true);
  });

  it("survives storage that throws (private mode): default mode, no crash", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("denied");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("denied");
    });
    await mountView();
    expect((tid("arena-kbmode-beginner").element as HTMLInputElement).checked).toBe(true);
    await tid("arena-kbmode-hidden").setValue(true); // writing must not throw either
    await nextTick();
  });

  it("a whole sprint leaves no other localStorage key behind", async () => {
    await startAndRun(30);
    await advance(30_000);
    expect(has("arena-results")).toBe(true);
    expect(Object.keys(localStorage).filter((k) => k !== "arena.keyboardMode")).toEqual([]);
  });
});

// ── on-screen keyboard ───────────────────────────────────────────────────────
describe("on-screen keyboard", () => {
  const mk = (props: Record<string, unknown>) => mount(ArenaKeyboard, { props: { layout: spanishLayout, mode: "beginner", ...props } });

  it("Beginner shows all 28 keys, with ñ large and ; small on its cap", () => {
    const w = mk({});
    expect(w.findAll("[data-code]")).toHaveLength(28);
    const semi = w.find('[data-code="Semicolon"]');
    expect(semi.text()).toContain("ñ");
    expect(semi.text()).toContain(";");
    expect(w.find('[data-code="KeyA"]').text()).toBe("A");
  });

  it("the quote key shows ´ and shows ¨ while Shift is held", async () => {
    const w = mk({});
    expect(w.find('[data-code="Quote"]').text()).toContain("´");
    await w.setProps({ shift: true });
    expect(w.find('[data-code="Quote"]').text()).toContain("¨");
  });

  it("Compact shows only the special keys plus the '´ + a e i o u' hint", () => {
    const w = mk({ mode: "compact" });
    expect(w.findAll("[data-code]").map((c) => c.attributes("data-code")).sort()).toEqual(["Quote", "Semicolon"]);
    expect(w.get('[data-testid="arena-keyboard-hint"]').text()).toContain("´ + a e i o u");
  });

  it("Hidden shows nothing", () => {
    expect(mk({ mode: "hidden" }).find('[data-testid="arena-keyboard"]').exists()).toBe(false);
  });

  it("glowing keys, a pending accent, and the drill's next key are marked", () => {
    const w = mk({ glow: ["KeyA"], pendingAccent: "acute", next: "KeyE" });
    expect(w.get('[data-code="KeyA"]').attributes("data-glow")).toBe("true");
    expect(w.get('[data-code="KeyB"]').attributes("data-glow")).toBe("false");
    expect(w.get('[data-code="Quote"]').attributes("data-pending")).toBe("true");
    expect(w.get('[data-code="Semicolon"]').attributes("data-pending")).toBe("false"); // not a dead key
    expect(w.get('[data-code="KeyE"]').attributes("data-next")).toBe("true");
  });
});

// ── the sprint loop ──────────────────────────────────────────────────────────
describe("countdown", () => {
  it("counts 3, 2, 1 and then starts", async () => {
    await mountView();
    await tid("arena-start").trigger("click");
    expect(text("arena-countdown-number")).toBe("3");
    await advance(1000);
    expect(text("arena-countdown-number")).toBe("2");
    await advance(1000);
    expect(text("arena-countdown-number")).toBe("1");
    await advance(1000);
    expect(has("arena-countdown")).toBe(false);
    expect(has("arena-prompt")).toBe(true);
  });

  it("restarts when the tab was hidden during it, instead of starting behind the user's back", async () => {
    await mountView();
    await tid("arena-start").trigger("click");
    await advance(1000);
    setVisibility("hidden");
    await advance(5000);
    expect(has("arena-countdown")).toBe(true);
    setVisibility("visible");
    await advance(TICK);
    expect(text("arena-countdown-number")).toBe("3");
    await advance(3000);
    expect(has("arena-countdown")).toBe(false);
  });
});

describe("prompt card", () => {
  it("shows the gloss large and [pos]/hint pills only when present", async () => {
    await startAndRun();
    // walk through words by skipping until we have seen one with and one without a hint
    const seenWith = { hint: false, without: false };
    const q = predictedQueue();
    for (let i = 0; i < esWords.length - 1 && !(seenWith.hint && seenWith.without); i++) {
      const w = q.next();
      expect(text("arena-prompt")).toBe(w.prompt);
      if (w.pos) expect(text("arena-pill-pos")).toBe(`[${w.pos}]`);
      else expect(has("arena-pill-pos")).toBe(false);
      if (w.context_hint) {
        expect(text("arena-pill-hint")).toBe(w.context_hint);
        seenWith.hint = true;
      } else {
        expect(has("arena-pill-hint")).toBe(false);
        seenWith.without = true;
      }
      press("Tab");
      await advance(ARENA_CONFIG.skipCooldownMs);
    }
    expect(seenWith).toEqual({ hint: true, without: true });
  });
});

describe("typing, auto-advance, skip", () => {
  it("advances the instant the word is typed (no Enter) and counts it", async () => {
    await startAndRun();
    const q = predictedQueue();
    const first = q.next();
    const second = q.next();
    expect(text("arena-prompt")).toBe(first.prompt);

    typeText(shortest(first));
    await nextTick();
    expect(text("arena-prompt")).toBe(second.prompt);
    expect(text("arena-solved")).toBe("Solved 1");
    expect(text("arena-buffer")).toBe("");
  });

  it("shows what is typed so far, including a pending accent glyph", async () => {
    await startAndRun();
    press("KeyX");
    press("Quote");
    await nextTick();
    expect(text("arena-buffer")).toBe("x´");
    expect(has("arena-pending")).toBe(true);
    press("Backspace");
    await nextTick();
    expect(text("arena-buffer")).toBe("x");
    expect(has("arena-pending")).toBe(false);
  });

  it("Tab skips, is preventDefault'ed even when held, and has a 250 ms cooldown", async () => {
    await startAndRun();
    const q = predictedQueue();
    q.next();
    const second = q.next();

    const e1 = press("Tab");
    expect(e1.defaultPrevented).toBe(true);
    await nextTick();
    expect(text("arena-skips")).toBe("Skips 1");
    expect(text("arena-prompt")).toBe(second.prompt);

    await advance(100);
    const e2 = press("Tab"); // inside the cooldown
    expect(e2.defaultPrevented).toBe(true); // focus must still never leave the page
    await nextTick();
    expect(text("arena-skips")).toBe("Skips 1");

    await advance(150); // 250 ms since the skip
    press("Tab");
    await nextTick();
    expect(text("arena-skips")).toBe("Skips 2");

    await advance(ARENA_CONFIG.skipCooldownMs);
    const held = press("Tab", { repeat: true });
    expect(held.defaultPrevented).toBe(true);
    await nextTick();
    expect(text("arena-skips")).toBe("Skips 2"); // held-key repeat ignored
  });

  it("claims the keys it uses and leaves browser shortcuts alone", async () => {
    await startAndRun();
    for (const code of ["KeyA", "Semicolon", "Quote", "Backspace", "Tab", "Space"]) {
      expect(press(code).defaultPrevented, code).toBe(true);
    }
    expect(press("KeyA", { ctrlKey: true }).defaultPrevented).toBe(false);
    expect(press("KeyR", { metaKey: true }).defaultPrevented).toBe(false);
    expect(press("F5").defaultPrevented).toBe(false);
    expect(press("Escape").defaultPrevented).toBe(false);
    await nextTick();
    // The buffer was emptied by the Tab skip above; had Ctrl+A / Cmd+R been typed it would read "ar".
    expect(text("arena-buffer")).toBe("");
  });

  it("keys glow for ~150 ms and then fade", async () => {
    await startAndRun();
    press("KeyA");
    await nextTick();
    const cap = () => wrapper!.get('[data-code="KeyA"]').attributes("data-glow");
    expect(cap()).toBe("true");
    await advance(ARENA_CONFIG.keyGlowMs - 1);
    expect(cap()).toBe("true");
    await advance(1);
    expect(cap()).toBe("false");
  });
});

describe("Esc twice to quit", () => {
  it("first Esc shows the banner for 2 s while typing and the clock continue", async () => {
    await startAndRun();
    press("Escape");
    await nextTick();
    expect(text("arena-quit-banner")).toBe("Press Esc again to quit");

    const first = predictedQueue().next();
    typeText(shortest(first)); // still typing under the banner
    await advance(1000);
    expect(text("arena-solved")).toBe("Solved 1");
    expect(text("arena-time")).toBe("29s");
    expect(has("arena-quit-banner")).toBe(true);

    await advance(1000);
    expect(has("arena-quit-banner")).toBe(false);
  });

  it("a second Esc inside the window returns to the lobby with no result", async () => {
    await startAndRun();
    press("Escape");
    await advance(500);
    press("Escape");
    await advance(TICK);
    expect(has("arena-lobby")).toBe(true);
    expect(has("arena-results")).toBe(false);
  });

  it("holding Esc never quits", async () => {
    await startAndRun();
    press("Escape");
    for (let i = 0; i < 20; i++) {
      await advance(30);
      press("Escape", { repeat: true });
    }
    expect(has("arena-sprint")).toBe(true);
  });
});

describe("focus lost overlay", () => {
  it("appears on window blur, disappears on focus, and never voids the run", async () => {
    await startAndRun();
    window.dispatchEvent(new Event("blur"));
    await nextTick();
    expect(text("arena-focus-lost")).toBe("Keyboard focus lost — click the page to keep typing (the clock is still running)");
    await advance(10_000); // a long time unfocused
    expect(has("arena-sprint")).toBe(true);
    window.dispatchEvent(new Event("focus"));
    await nextTick();
    expect(has("arena-focus-lost")).toBe(false);
    expect(text("arena-time")).toBe("20s"); // the clock ran the whole time
  });
});

describe("hidden tab", () => {
  it("hidden for more than 1.5 s voids the run with a message", async () => {
    await startAndRun();
    setVisibility("hidden");
    await advance(1600);
    setVisibility("visible");
    await nextTick();
    expect(has("arena-voided")).toBe(true);
    expect(text("arena-voided")).toContain("Run voided");
    expect(has("arena-results")).toBe(false);
  });

  it("a brief 1.0 s background does not void it, and the clock keeps wall-clock time", async () => {
    await startAndRun();
    await advance(5000);
    setVisibility("hidden");
    await advance(1000);
    setVisibility("visible");
    await advance(TICK);
    expect(has("arena-sprint")).toBe(true);
    expect(text("arena-time")).toBe("24s"); // 30 − 5 − 1 − 0.05, rounded up
  });
});

// ── results ──────────────────────────────────────────────────────────────────
describe("results screen", () => {
  it("shows score, words solved, typing accuracy, skips, average solve time and the skipped-word review", async () => {
    await startAndRun(30);
    const q = predictedQueue();
    const a = q.next();
    const b = q.next();
    const c = q.next();

    await advance(1200);
    typeText(shortest(a)); // solved
    await advance(4000);
    press("Tab"); // skips b
    await advance(2800);
    typeText(shortest(c)); // solved
    await advance(30_000);
    await nextTick();

    expect(has("arena-results")).toBe(true);
    const units = effortUnits(shortest(a), "es") + effortUnits(shortest(c), "es");
    expect(text("arena-net-score")).toBe(String(units)); // accuracy 100%, Unranked: no skip deduction
    expect(text("arena-words-solved")).toBe("2");
    expect(text("arena-accuracy")).toBe("100.0%");
    expect(text("arena-skip-count")).toBe("1");
    expect(text("arena-avg-solve-time")).toBe("2.0s");

    const items = wrapper!.findAll('[data-testid="arena-review-item"]');
    const last = q.next();
    expect(items).toHaveLength(2);
    expect(items[0]!.text()).toContain(b.answer);
    expect(items[0]!.text()).toContain(b.prompt);
    expect(items[1]!.text()).toContain(last.answer);
    expect(items[1]!.text()).toContain("Time expired");
    expect(has("arena-add-to-deck")).toBe(false);

    const answers = () => tid("arena-review").findAll("strong").map(el => el.text());
    await tid("arena-filter-solved").trigger("click");
    expect(answers()).toEqual([shortest(a), shortest(c)]);
    await tid("arena-filter-all").trigger("click");
    expect(answers()).toEqual([shortest(a), b.answer, shortest(c), last.answer]);
    await tid("arena-filter-needs").trigger("click");
    expect(answers()).toEqual([b.answer, last.answer]);
    expect(text("arena-skip-count")).toBe("1");
  });

  it("reveals an untouched prompt without scoring it or claiming perfect accuracy", async () => {
    await startAndRun(30);
    await advance(30_000);
    expect(text("arena-review-item")).toContain(predictedQueue().next().answer);
    expect(text("arena-review-item")).toContain("No penalty");
    expect(text("arena-skip-count")).toBe("0");
    expect(text("arena-net-score")).toBe("0");
    expect(text("arena-avg-solve-time")).toBe("—");
    expect(text("arena-accuracy")).toBe("—");
    await tid("arena-filter-solved").trigger("click");
    expect(has("arena-review-empty")).toBe(true);
  });

  it("counts only explicit skips when time expires mid-answer", async () => {
    await startAndRun(30);
    press("Tab");
    await advance(ARENA_CONFIG.skipCooldownMs);
    press("KeyZ");
    await advance(30_000);
    expect(text("arena-accuracy")).toBe("—");
    expect(text("arena-skip-count")).toBe("1");
    expect(text("arena-words-solved")).toBe("0");
    expect(text("arena-net-score")).toBe("0");
    expect(text("arena-review")).toContain("Time expired");
  });

  it("Play again starts a fresh sprint; Back to lobby returns", async () => {
    await startAndRun(30);
    await advance(30_000);
    await tid("arena-again").trigger("click");
    expect(has("arena-countdown")).toBe(true);
    await advance(3000);
    await advance(30_000);
    await tid("arena-back").trigger("click");
    expect(has("arena-lobby")).toBe(true);
  });
});

// ── Stage 2 question: throughput and clock ───────────────────────────────────
describe("Stage 2 question: ~10 keystrokes/second without dropped input, and an honest clock", () => {
  it("a 60 s sprint at 10 keys/s (599 keys): every key is accounted for", async () => {
    await startAndRun(60);
    const q = predictedQueue();
    let word = q.next();
    let keys = keysFor(shortest(word));
    let at = 0;
    let solvedUnits = 0;
    let solvedWords = 0;
    let sent = 0;

    for (let i = 1; i <= 599; i++) {
      await advance(100); // 10 keystrokes per second
      const k = keys[at++]!;
      press(k.code, { shiftKey: !!k.shift });
      sent++;
      if (at === keys.length) {
        solvedUnits += effortUnits(shortest(word), "es");
        solvedWords++;
        word = q.next();
        keys = keysFor(shortest(word));
        at = 0;
      }
    }
    await nextTick();
    // The last word is half-typed: its buffer (+ a pending accent, if any) holds the rest.
    const partial = effortUnits(text("arena-buffer").replace(/[´¨]/g, ""), "es") + (has("arena-pending") ? 1 : 0);
    expect(solvedUnits + partial).toBe(sent); // not one key dropped, none double-counted
    expect(sent).toBe(599);

    await advance(100); // elapsed = 60 000 ms exactly: the sprint ends
    press("KeyA"); // a key after the end must not count
    await nextTick();
    expect(has("arena-results")).toBe(true);
    expect(text("arena-words-solved")).toBe(String(solvedWords));
    expect(text("arena-net-score")).toBe(String(solvedUnits)); // 100% accuracy
    expect(solvedWords).toBeGreaterThan(50); // ≈10 keys/s really did flow through (59.9 s of typing)
  });

  it("the displayed clock tracks wall-clock at every checkpoint of a 60 s run", async () => {
    await startAndRun(60);
    let elapsed = 0;
    for (const step of [50, 950, 4000, 1, 7999, 12_000, 20_000, 14_000]) {
      await advance(step);
      elapsed += step;
      const shown = Number(text("arena-time").replace("s", ""));
      expect(shown, `after ${elapsed} ms`).toBe(Math.ceil((60_000 - elapsed) / 1000));
    }
  });

  it("the run ends within one UI tick (≤ 50 ms) of the nominal end — well inside the 100 ms budget", async () => {
    await startAndRun(30);
    await advance(30_000 - 1);
    expect(has("arena-sprint")).toBe(true); // 1 ms early: still running
    await advance(TICK);
    expect(has("arena-results")).toBe(true); // detected within one redraw tick
    expect(TICK).toBeLessThanOrEqual(100);
  });
});

// ── boundaries ───────────────────────────────────────────────────────────────
describe("no network, clean-up", () => {
  it("a complete sprint makes no fetch, XHR or WebSocket call", async () => {
    const fetchSpy = vi.fn();
    const xhrSpy = vi.fn();
    const wsSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    vi.stubGlobal("XMLHttpRequest", xhrSpy);
    vi.stubGlobal("WebSocket", wsSpy);

    await startAndRun(30);
    typeText(shortest(predictedQueue().next()));
    press("Tab");
    await advance(30_000);
    expect(has("arena-results")).toBe(true);

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(xhrSpy).not.toHaveBeenCalled();
    expect(wsSpy).not.toHaveBeenCalled();
  });

  it("leaving mid-sprint removes every listener and timer (no stray events afterwards)", async () => {
    await startAndRun(30);
    const before = vi.getTimerCount();
    expect(before).toBeGreaterThan(0);
    wrapper!.unmount();
    wrapper = null;
    expect(vi.getTimerCount()).toBe(0);
    expect(() => {
      press("KeyA");
      press("Escape");
      setVisibility("hidden");
      window.dispatchEvent(new Event("blur"));
    }).not.toThrow();
  });
});

// ── warm-up drill ────────────────────────────────────────────────────────────
describe("warm-up drill", () => {
  const mkDrill = () => mount(ArenaDrill, { attachTo: document.body });

  it("walks ñ → á → … using the real key positions, then reports completion", async () => {
    const w = mkDrill();
    expect(w.get('[data-testid="arena-drill-target"]').text()).toBe("ñ");
    expect(w.get('[data-testid="arena-drill-progress"]').text()).toBe("1 / 10");

    press("Semicolon");
    await nextTick();
    expect(w.get('[data-testid="arena-drill-target"]').text()).toBe("á");
    expect(w.get('[data-code="Quote"]').attributes("data-next")).toBe("true"); // points at the quote key

    press("Quote");
    await nextTick();
    expect(w.get('[data-code="KeyA"]').attributes("data-next")).toBe("true"); // then at the vowel

    press("KeyA"); // completes the á we started
    for (const target of ["é", "í", "ó", "ú", "ü", "año", "café", "pingüino"]) {
      await nextTick();
      expect(w.get('[data-testid="arena-drill-target"]').text()).toBe(target);
      typeText(target);
    }
    await nextTick();
    expect(w.get('[data-testid="arena-drill-done"]').text()).toContain("Drill complete");
    w.unmount();
  });

  it("Tab skips a prompt and Esc leaves the drill", async () => {
    const w = mkDrill();
    const tab = press("Tab");
    expect(tab.defaultPrevented).toBe(true);
    await nextTick();
    expect(w.get('[data-testid="arena-drill-target"]').text()).toBe("á");

    press("Escape");
    expect(w.emitted("exit")).toHaveLength(1);
    w.unmount();
  });

  it("opens from the lobby and returns to it", async () => {
    await mountView();
    await tid("arena-drill-open").trigger("click");
    expect(has("arena-drill")).toBe(true);
    await tid("arena-drill-exit").trigger("click");
    expect(has("arena-lobby")).toBe(true);
  });
});
