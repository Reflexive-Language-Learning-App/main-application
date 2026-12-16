// Time-dependent logic never calls performance.now() directly: it is handed a Clock.
// Production passes `performanceClock`; tests pass a hand-driven fake.

export interface Clock {
  /** Monotonic milliseconds (same meaning as performance.now()). */
  now(): number;
}

export const performanceClock: Clock = {
  now: () => performance.now(),
};
