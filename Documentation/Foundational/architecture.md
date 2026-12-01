# Architecture

> **Kind:** foundational · **Status:** decided, pre-implementation — no code exists yet · **Truth lives in:** this doc until implementation begins, then `Source-code/` (fix this file in the same change if they disagree)

Describes the system-level shape the backend and data flow are built against. This is settled at the pattern level per [Axiom 2](project_axioms.md) (built to scale without fundamental rewrites); it is not a finished spec — module boundaries, exact folder layout, and the job-queue implementation still need to be worked out in [`../Implementation/`](../Implementation/README.md) once build work starts. The frontend architecture is explicitly **not** decided; see [Frontend](#frontend--undecided) below.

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

## Code organization — vertical slices within each module

Inside a module, code is **not** split into horizontal layers (`controllers/`, `services/`, `repositories/`). Each feature gets one self-contained folder holding everything that feature needs — its API endpoint, input validation, business logic, and database query together — rather than spreading one feature's code across three parallel layer folders.

Module folders define the domain boundary; vertical slices organize the features inside that boundary. A new feature means adding one new slice folder, not touching three existing layer folders at once, and a feature can be read, tested, or deleted as one unit.

## Data flow — request/response, plus internal event-driven for background work

Most user-facing actions (loading a review queue, submitting a sprint run, saving a profile setting) are plain synchronous request/response: standard HTTP/RPC calls, handled and answered in the same request.

Background work that doesn't need to block the user — sending emails, running the async GenAI jobs (Lyric Lab extraction, the daily culture drill worker, post-sprint memory hooks), processing webhooks — goes through lightweight internal events or a job queue instead. This keeps modules decoupled from each other's background work: a module publishes an event or enqueues a job without needing to know which module (if any) handles it, consistent with the module-boundary goal above.

## Frontend — undecided

No frontend architecture is locked in. The current placeholder direction, not yet decided and not to be treated as settled: a component-based client/server model — a reactive frontend (e.g. React/Next.js) where UI components bind to state hooks acting as the ViewModel layer, talking to the backend over a typed API layer (matching the request/response shape above).

This needs to go through [`Proposal`](../Proposal/README.md) before it's treated as decided, the same as the rest of the stack specifics in [`initial Idea.md`](initial%20Idea.md).
