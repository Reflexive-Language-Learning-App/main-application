# Architecture

> **Kind:** foundational · **Status:** decided, pre-implementation — no code exists yet · **Truth lives in:** this doc until implementation begins, then `Source-code/` (fix this file in the same change if they disagree)

Describes the system-level shape the backend, frontend, and data flow are built against. This is settled at the pattern level per [Axiom 2](project_axioms.md) (built to scale without fundamental rewrites); it is not a finished spec — exact folder layouts and the job-queue/concurrency implementation still need to be worked out in [`../Proposal/`](../Proposal/README.md) and [`../Implementation/`](../Implementation/README.md) before build work starts. Concrete V1 technology selections live in [`tech_stack.md`](tech_stack.md).

## Deployment topology — modular monolith

One backend application is built and deployed as a single unit — one process, one deploy, one set of infrastructure to run and monitor. This keeps hosting cost, operational surface, and DevOps complexity low while the project is small, per [Axiom 2](project_axioms.md)'s scalability requirement without over-building for a scale the project isn't at yet.

Internally, the monolith is still split by domain, each domain isolated in its own top-level module folder so boundaries are explicit in the codebase even though everything ships together. Candidate module boundaries, drawn from the feature tracks in [`initial Idea.md`](initial%20Idea.md) (not finalized — subject to the normal [`Proposal` → `Implementation`](../README.md) process before being locked in):

| Module | Covers |
| :--- | :--- |
| `Identity` | Accounts, auth, guest-mode, user profiles (Track C). |
| `Immersion` | Track A: vocabulary, FSRS review queue, Lyric/Text Lab, cloze reader, daily drills. |
| `ReflexArena` | Track B: sprint configuration, the timed typing engine's server-side scoring/anti-cheat, arithmetic mode. |
| `Social` | Track C: leaderboards, public decks, upvotes. |
| `Content` | Shared vocabulary/sentence/media data and the async GenAI jobs that populate it. |

A module may depend on another module's public interface, never on its internals, so any module could later be pulled out into its own service without a rewrite of the rest — the point of a modular monolith over a monolith with no internal boundaries.

## Code organization — function-oriented vertical slices within each module

Inside a module, code is **not** split into horizontal layers (`controllers/`, `services/`, `repositories/`). Each feature gets one self-contained folder holding everything that feature needs — its API endpoint, input validation, business logic, and database query together — rather than spreading one feature's code across three parallel layer folders.

Within each vertical slice, Python code follows a **function-oriented** convention by default:
- Plain functions implement endpoint handlers, validation, domain logic, and queries.
- **Pydantic v2** models and `dataclass` types serve strictly as typed data containers.
- Python `Protocol` interfaces and lightweight adapter classes are reserved for swappable external boundaries (e.g., `LLMProvider`, TTS, Object Storage).

Module folders define the domain boundary; vertical slices organize the features inside that boundary. A new feature means adding one new slice folder, not touching three existing layer folders at once, and a feature can be read, tested, or deleted as one unit.

## Data flow — request/response, plus internal event-driven for background work

Most user-facing actions (loading a review queue, submitting a sprint run, saving a profile setting) are plain synchronous request/response: standard HTTP/RPC calls, handled and answered in the same request.

Background work that doesn't need to block the user — sending emails, running the async GenAI jobs (Lyric Lab extraction, the daily culture drill worker, post-sprint memory hooks), processing webhooks — goes through lightweight internal events or a job queue instead. This keeps modules decoupled from each other's background work: a module publishes an event or enqueues a job without needing to know which module (if any) handles it, consistent with the module-boundary goal above.

## Frontend — component-based Vue 3 SPA/PWA

The frontend is a static, client-side **Vue 3** (`<script setup>` + TypeScript) SPA/PWA built with **Vite** (see [`tech_stack.md`](tech_stack.md)):

- **Composables as the reactive logic layer:** Stateful domain logic and browser-API integrations (e.g., `useKeyMapper`, `useSprintEngine`) live in isolated Vue Composition API composables, keeping UI components focused on presentation and making core sprint/input logic independently unit-testable with `Vitest`.
- **State & routing:** **Pinia** holds shared client state (active session, user preferences, language context) and **Vue Router** handles view navigation.
- **Typed API boundary:** The frontend communicates with the FastAPI modular monolith exclusively over a typed REST/OpenAPI client layer, preserving clean separation so a Phase 2 mobile client (Capacitor or native) can target the same API without backend rewrites.
