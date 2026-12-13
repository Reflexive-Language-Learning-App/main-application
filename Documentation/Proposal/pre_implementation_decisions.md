# Pre-Implementation Decisions

> **Status:** Proposal (open questions — partially resolved)
> **Companion to:** `Documentation/Foundational/architecture.md`, `Documentation/Foundational/tech_stack.md`
> **Date:** 2026-12-04

These are open questions whose answers are expensive to change once code exists — they get decided here (or promoted into `Foundational/architecture.md` / `tech_stack.md` once settled), not discovered mid-implementation. Ordered by priority: items that gate the API/data shape of Milestone 1–2 first, items that are real but locally fixable later last.

---

## Priority 1 — gates the API shape; wrong now means a rebuild later

### 1. What crosses the wire for scoring
> **Status:** Proposed / Resolved in [`reflex_arena.md`](reflex_arena.md#9-wire-contract--layered-anti-cheat-resolves-decisions-1--2)

`ReflexArena` adopts **local 0ms auto-advance** paired with a **single end-of-sprint event-log submission (`POST /sprints/{session_id}/submit`)** containing per-word `{word_id, typed_answer, reaction_ms, deleted_units, is_skipped}` records and inter-keystroke interval stats. The server independently verifies every answer against the issued session batches and recomputes `Net Score`, `Typing Accuracy %`, and `is_struggling` flags. This avoids per-keystroke network lag and free-tier WebSocket drops while staying extensible to post-V1 keystroke heatmaps without a contract rewrite.

### 2. Anti-cheat / authoritative time source
> **Status:** Proposed / Resolved in [`reflex_arena.md`](reflex_arena.md#9-wire-contract--layered-anti-cheat-resolves-decisions-1--2)

Authoritative sprint duration is enforced via a server-side `sprint_session` row (`started_at = NOW()`, `expires_at = NOW() + duration + 2.5s` network grace window, plus `sum(reaction_ms) <= duration + 500ms`), keeping the backend stateless across multiple instances. Combined with single-use session idempotency, batch-bound `word_id` verification, realistic unit-speed ceilings (replacing the loose `score × 250ms` heuristic), and inter-keystroke cadence variance checks.

### 3. Render cold-start vs. the reflex-timing core loop
> **Status:** Resolved for V1 demos in [`reflex_arena.md`](reflex_arena.md#10-decision-register): the server is warmed manually before a demo; a keep-alive pinger and Neon tuning are deferred.
Render's free tier spins down after ~15 min idle and takes 30–50+ seconds to wake. For most apps that's an annoyance; for an app whose core loop is "open it, sprint immediately," a cold first request directly undercuts the product's own value proposition.
- Needs a decision now: accept it for V1 demo-only use, pay for a non-sleeping tier, or add a keep-alive ping (which itself eats into the $0 story).
- Doesn't get fixed later without either a cost decision or a UX decision (loading-state design) — it's a product decision, not a config tweak.

### 4. Cross-origin auth between frontend and backend hosts
> **Status:** Resolved in [`Foundational/design-notes.md`](../Foundational/design-notes.md#identity--auth-v1-emailpassword-sessions-verification-reset-account-lifecycle) (Identity & Auth)

Frontend on Vercel/Cloudflare Pages, backend on Render/HF Spaces — different origins. This is what ruled out Neon Auth (it doesn't support that split) and settled on `fastapi-users`' cookie transport (`SameSite=None; Secure`) with a bearer/`both` fallback specifically for Safari/iOS ITP, which blocks third-party cookies unconditionally.

---

## Priority 2 — won't surface until real concurrent load or real content volume; Axiom 6 argues for deciding before calling any baseline "healthy"

### 5. Connection pooling against Neon's scale-to-zero model
Three pooling layers must agree and currently don't have a stated contract:
- SQLAlchemy async pool must target Neon's **pooled** (PgBouncer-backed, transaction-mode) endpoint, not the direct endpoint, or the connection limit is exhausted fast.
- Transaction-mode pooling breaks session-level assumptions: prepared-statement caching and session-level `SET`/advisory locks don't behave as they would on a direct connection — a silent correctness risk, not a loud error.
- Cold-start latency after scale-to-zero needs to be measured and decided against (accept it, or keep a warm path for ranked-leaderboard traffic).
- Needs fixing before the SQLAlchemy engine config and first Alembic migration exist — the kind of thing that works in dev and breaks under the first real load test.

### 6. Job idempotency and delivery semantics
Background jobs (Lyric Lab extraction, daily drill generation) will be redelivered under normal crash-and-retry failure modes unless explicitly designed against.
- At-least-once vs. at-most-once delivery must be chosen, and handlers designed accordingly (e.g., upsert keyed on a job UUID) to avoid silent duplicate inserts or duplicate GenAI billing.
- Interacts directly with the concurrency-model choice (§11): if the transcription worker process crashes mid-job (plausible under the stated tight VRAM/RAM budget), does the orchestrator retry safely?

### 7. Content/word-ID stability across re-seeding
`seed_language.py` is rerunnable against live data sources (`wordfreq`, Kaikki snapshots change over time). If re-seeding changes word IDs, every user's `missed_word_ids`, FSRS state, and leaderboard history silently orphans.
- Needs an explicit stable-ID strategy (content-hash-based IDs, or versioned decks) decided before the first seed run touches a database anyone has real progress in.
- **Disambiguation constraint (from [`reflex_arena.md`](reflex_arena.md#31-preventing-ambiguous-prompts-axiom-1)):** Any deterministic word-ID hash must be computed over `(language_code, target_word, reading, sense_tag)` rather than `target_word` alone so homographs (e.g., Japanese `辛い` as *karai* vs. *tsurai*) never collide during seeding.

### 8. GenAI output quality control for language-learning correctness
The LLM swappable adapter generates learning content (drills, possibly translations/explanations). A hallucinated translation or wrong grammatical note is a direct hit to Axiom 1 (genuine learning utility), not just a UI bug.
- Needs a decision: human review queue before content goes live, confidence-based gating, or accept-and-flag-for-correction.
- Shapes the `Content` module's schema (e.g. a `review_status` field) — a pre-schema decision, not a post-launch fix.

### 9. Observability from day one
Nothing in the stack addresses error tracking, request tracing, or job-failure alerting — relevant given §6's job-idempotency gap, since you need to *see* a retry storm to know it's happening.
- Not expensive to add later in the abstract, but "verify baseline is healthy" (Axiom 6) is unenforceable without it, so this is a pre-Milestone-1 gap, not a nice-to-have.

---

## Priority 3 — mostly a V1-scope question; becomes urgent only if post-V1 precision features get pulled forward

### 10. Platform: web/JS ecosystem vs. native/cross-platform
| Concern | Risk under current plan (Vue 3 PWA, browser APIs) | Native/cross-platform alternative |
|---|---|---|
| Reflex timing precision | Main thread shares GC pauses, JIT tier deopts, and layout/paint with input handling. `performance.now()` is deliberately clamped/jittered post-Spectre. | AOT-compiled code (Dart/Swift/Kotlin), unclamped OS clocks, GC not sharing a thread with render/composite. |
| `event.code` key-mapper on mobile | `KeyboardEvent.code` reflects physical key position; soft keyboards don't reliably emit it. The core reflex-arena mechanic disappears on the platform most users will use daily. | iOS Custom Keyboard Extension / Android `InputMethodService` can replace the system keyboard entirely — categorically unavailable from inside a browser sandbox. |
| Audio scheduling | `<audio>`/Web Audio API latency varies by browser; contends with main-thread GC. | `AVAudioEngine` / `AAudio`/`Oboe` give near-sample-accurate scheduling on a dedicated real-time thread. |
| Frame pacing | Compositor-driven `requestAnimationFrame`, quantized to vsync. | Dedicated raster thread decoupled from UI thread. |
| Thread priority control | No OS-level priority/QoS hints from JS. | Explicit priority classes to protect the sprint loop from background GenAI work. |
| iOS PWA constraints | Web Push only on iOS 16.4+, with background execution and storage-eviction caveats under ITP. | Native/Capacitor shell sidesteps platform-specific carve-outs. |

**Counterweights:**
- Current V1 scoring and server-side anti-cheat tolerance (`reflex_arena.md` §9) work cleanly on JS — the timing precision risk concentrates in roadmapped features (per-key latency heatmaps), not V1.
- A full native rewrite forfeits the $0/month hosting story and Vue's hiring/iteration-speed advantage — a real cost against Axiom 4 and Axiom 6, especially pre-implementation.
- Capacitor-wrapping the existing Vite SPA (already the stated Phase-2 path) buys native shell + push + background execution without a rewrite — but does **not** fix the `event.code`-on-mobile gap, since it's still a WebView running web input APIs.
- Flutter's `HardwareKeyboard`/`KeyEvent.physicalKey` is a legitimate direct comparison point if scancode-level input is the actual requirement.

**Decision needed:** Is the mobile key-mapper gap acceptable for V1 (demo-first, desktop-primary), or does it force a cross-platform framework decision before Milestone 2 starts?

### 11. Concurrency model choice per workload
A single stack conflates four distinct mechanisms (OS thread, OS process, JS Worker, WASM) with different isolation/sharing properties.

**Per-workload decisions:**
- **Key input capture:** pinned to main thread by necessity (Workers have no DOM access). No mechanism choice here — just an acknowledged constraint.
- **Script engines (`wanakana`, `hangul-js`):** small, synchronous, string-heavy. Worker/WASM offload likely net negative — `postMessage` clone cost or WASM boundary marshaling for short strings can exceed the cost of running inline.
- **Client-side heavy compute (post-V1: phoneme scoring, client FSRS optimization):** candidate for WASM, but only where payload is numeric; string/Unicode-heavy work keeps paying boundary-copy cost.
- **`SharedArrayBuffer` availability:** gated behind `COOP`/`COEP` headers. If real shared memory between a Worker and main thread is ever needed, this must be decided and tested early — it affects hosting config, not just code.
- **Server-side (FastAPI/Python):** CPython's GIL means OS threads do not parallelize CPU-bound work. `faster-whisper` transcription run naively inside an `async def` handler can block the event loop for all concurrent requests. Needs a genuine **process** boundary (`ProcessPoolExecutor`, or a separate worker process/container) — not a thread, and not "inside the modular monolith" left unspecified.
  - CTranslate2 does release the GIL during inference, so naive threading may look fine at low concurrency — the failure mode shows up under load, per Axiom 6.
  - Full Celery+Redis may be over-engineering relative to Axiom 4 for a $0/month single-instance target; a bounded `ProcessPoolExecutor` may be the right-sized answer.

**Decision needed:** `architecture.md`'s "internal events or a job queue" line must specify same-process-different-thread vs. separate-process, because that determines whether GIL contention is a real risk.

---

## Priority 4 — real, but more locally fixable later without touching other modules

### 12. Concurrent write correctness on leaderboards
Postgres defaults to `READ COMMITTED`. A denormalized "best score" row updated by two racing submissions is a classic lost-update.
- `SELECT ... FOR UPDATE` — simple, pessimistic, costs lock contention under hot leaderboard traffic.
- `SERIALIZABLE` + retry-on-conflict — correct, but adds retry-logic complexity against Neon's serverless connection model.
- **Append-only `sprint_runs`, compute "best" via `MAX`/window function at read time** — sidesteps the race by construction; likely the right default under Axiom 4, but should be a stated decision, not an accident of migration order.

### 13. JSONB vs. normalized columns on hot paths
Schema leans heavily on `JSONB` (`config_json`, `missed_word_ids`, `chunks_json`, `questions_json`, `accepted_answers`).
- JSONB needs explicit GIN indexes to be queryable efficiently; the planner's selectivity estimates on JSONB are weaker than on typed columns.
- `accepted_answers` is read on every sprint grading check — a hot path. Deserializing a JSONB blob per check vs. a normalized `word_variants` table joined once is a real parse-cost and cache-locality tradeoff, given the timing sensitivity established in §10.

### 14. Service worker / PWA cache invalidation strategy
`vite-plugin-pwa` defaults to generating a service worker, but no caching strategy split is specified.
- Static assets (vocab, audio, images) can be cache-first per the "Offline/Demo Resilience" guardrail.
- FSRS state and leaderboard data must **never** be served stale — needs network-only or short-TTL stale-while-revalidate.
- An undifferentiated default `Workbox` strategy will get this wrong in one direction or the other; needs an explicit split before the service worker config is generated.

### 15. Third-party data licensing on shipped content
Kaikki.org, Tatoeba, Pixabay/Unsplash, and OpenMoji each carry different license/attribution terms (Tatoeba, for instance, is CC-BY per-sentence with per-contributor attribution).
- A legal/product-surface decision, not an implementation detail — an in-product attribution UI needs designing before content ships, not discovered at launch review.

### 16. Accessibility vs. the core mechanic
A reflex-typing core loop is inherently hostile to screen-reader users and anyone with motor-timing impairments.
- Doesn't block V1, but it's cheaper to decide now ("Immersion track is the accessible path; Reflex Arena is explicitly not, and that's fine") than to retrofit after the UI assumes raw keystroke timing everywhere.

---

## Using this doc

Each item above resolves one of two ways:
- **Promoted** — the answer becomes a stated decision in `Foundational/architecture.md`, `Foundational/tech_stack.md`, or a dedicated feature proposal (moved per the normal [lifecycle rule](README.md)).
- **Deferred** — explicitly marked out of scope for V1 here, with the reasoning kept (not silently dropped), so a later contributor doesn't have to rediscover the tradeoff.

Nothing here should be "discovered" mid-implementation — if work on a module starts before its relevant item is resolved one way or the other, that's a process break per Axiom 6.
