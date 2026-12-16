import type { ArenaWord } from "./types";

/** Returns a number in [0, 1), like Math.random. */
export type Rng = () => number;

/** Unbiased Fisher–Yates; returns a new array and leaves the input untouched. */
export function shuffle<T>(items: readonly T[], rng: Rng = Math.random): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j]!, out[i]!];
  }
  return out;
}

/** Small deterministic generator (mulberry32) so tests can reproduce a word order. */
export function createSeededRng(seed: number): Rng {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export interface WordQueue {
  next(): ArenaWord;
}

/**
 * Words in shuffled order with no repeats inside a pass. If a sprint outlasts the
 * pool (a fast typist can), a fresh shuffled pass begins — and its first word is
 * never the word just shown.
 */
export function createWordQueue(words: readonly ArenaWord[], rng: Rng = Math.random): WordQueue {
  if (words.length === 0) throw new Error("createWordQueue needs at least one word");
  let pool = shuffle(words, rng);
  let index = 0;
  let last: ArenaWord | null = null;

  return {
    next(): ArenaWord {
      if (index >= pool.length) {
        pool = shuffle(words, rng);
        index = 0;
        if (pool.length > 1 && pool[0] === last) {
          [pool[0], pool[1]] = [pool[1]!, pool[0]!];
        }
      }
      last = pool[index++]!;
      return last;
    },
  };
}
