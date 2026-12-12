# Tech Stack

> **Kind:** foundational · **Status:** decided, pre-implementation — no code exists yet  
> **Location:** `Documentation/Foundational/tech_stack.md`  
> **Date:** 2026-12-04  
> **Aligned With:** `Documentation/Foundational/project_axioms.md`, `Documentation/Foundational/architecture.md`

---

## 1. Executive Summary

This document defines the settled V1 technology stack for the **Multi-Script Language Reflex & Immersion Platform**. It is designed to operate on a **$0/month development and demo tier** while upholding the settled **modular monolith** backend architecture, enabling zero-latency multi-script typing in the browser, and preserving a clean enterprise scaling path.

---

## 2. Settled Stack Breakdown

### 2.1 Frontend (Web-First PWA)
* **Framework:** **Vue 3** (Composition API + `<script setup>`) with **TypeScript**
* **Build Tool & PWA:** **Vite** + **`vite-plugin-pwa`** (produces a static `dist/` SPA bundle)
* **Routing & State:** **Vue Router** + **Pinia** (official Vue ecosystem tooling)
* **Styling:** **Tailwind CSS**
* **Retention & Notifications:**
  * **Web Push (PWA)** for Desktop, Android, and opt-in iOS Home Screen users.
  * **Actionable Email Digests** (triggered by backend event queue) as a universal cross-platform fallback.
  * **Phase 2 Mobile Path:** Because Vite outputs a static client-side bundle, the app can be wrapped cleanly in **Capacitor** (or paired with a native/KMP/Flutter mobile client against the same API) in Phase 2 without rewriting V1.

### 2.2 Multi-Script Input & Reflex Layer (Client-Side)
* **Physical Key Interception:** Native Browser `KeyboardEvent.code` (`keydown`/`keyup`)
* **Keyboard Layouts:** `simple-keyboard-layouts` JSON maps for 9 Tier-1 languages + a **custom Tamil layout JSON** (since Tamil is not bundled by default)
* **Script Engines:**
  * **Japanese:** `wanakana` (Romaji-to-Kana IME + Direct ANSI-adapted JIS Kana toggle)
  * **Korean:** `hangul-js` (or `es-hangul`) for Jamo-to-syllable block composition
  * **Indic (Hindi/Tamil) & Arabic:** Native browser Unicode shaping, combining matras, and CSS `dir="rtl"`
* **Answer Grading Normalization:** Native `String.prototype.normalize("NFC")`

### 2.3 Backend (Single-Runtime Modular Monolith)
* **Runtime & Framework:** **Python 3.14+** + **FastAPI** (1 process, 1 deploy)
* **Coding Paradigm:** **Function-oriented vertical slices** by default.
  * Plain functions handle feature logic, validation, and queries inside each module (`Identity`, `Immersion`, `ReflexArena`, `Social`, `Content`).
  * **Pydantic v2** models / `dataclass` are used strictly as typed data containers.
  * Python `Protocol` / lightweight adapter classes are used **only** at swappable external boundaries (e.g., `LLMProvider`, TTS, Object Storage).
* **Spaced Repetition:** `py-fsrs`
* **Background Jobs & Scheduling:** `APScheduler` / internal event-driven worker inside the modular monolith (Daily Regional Culture Drills, Lyric Lab extraction, Memory Hooks, Email nudges)
* **Media & GenAI Services:**
  * **Transcription (Lyric Lab):** `faster-whisper` (swappable to cloud Whisper API)
  * **Neural TTS:** `edge-tts`
  * **GenAI:** Swappable `LLM_PROVIDER` adapter (`local_ollama` vs. hosted cloud API) outputting Pydantic-validated JSON

### 2.4 Database, ORM & Authentication
* **Cloud Database (Staging & Production):** **Neon (Serverless PostgreSQL 18)** — scale-to-zero compute, instant database branching, native `JSONB` indexing, and `pgvector` support.
* **Local Development & Testing Database:** **Local PostgreSQL 18 via Docker** (`postgres:18` pinned) — ~1ms local latency, 100% offline, and 100% SQL/dialect parity with Neon.
* **ORM & Migrations:** **SQLAlchemy 2.0 (async)** + **Alembic**
* **Authentication:** **`fastapi-users`** (async SQLAlchemy) — opaque DB-backed sessions (cookie default, bearer/`both` fallback for Safari), not Neon Auth: Neon's own docs rule out a standalone cross-domain frontend/backend split like this project's Vercel↔Render topology (see `Foundational/design-notes.md`, Identity & Auth). An unauthenticated **Guest / Try-First Mode** for instant Reflex Sprints and Script Primer exploration is still planned but not yet built — see `Proposal/out-of-scope-for-v1/login/guest-account-migration.md`.
* **Password Strength:** **`zxcvbn`** (score-based, not rule-based; wired into `UserManager.validate_password` — see `Foundational/design-notes.md`, Identity & Auth) — PyPI `zxcvbn` 4.5.0+, not the separate `zxcvbn-python` package.

### 2.5 Object Storage, Media & Hosting ($0 Tier)
* **Object Storage:** **Cloudflare R2** (10 GB free storage, $0 egress) for pre-generated `edge-tts` `.mp3` clips and cached word images.
* **Offline Data Seeding (ETL):** Standalone local Python script (`seed_language.py`) using `wordfreq`, `Kaikki.org`, `Tatoeba`, `edge-tts`, Pixabay/Unsplash APIs, and OpenMoji.
* **Hosting:**
  * **Frontend:** Vercel or Cloudflare Pages ($0 tier)
  * **Backend:** Render or Hugging Face Spaces (Docker, $0 tier)

### 2.6 Automated Testing Stack
* **Backend Unit & Integration Tests:** **`pytest`** + **`httpx`** (async FastAPI test client) running against Local Docker Postgres (`postgres:18`).
* **Frontend Unit & Composable Tests:** **`Vitest`** (testing `useKeyMapper`, `useSprintEngine`, Unicode normalization, and UI logic).
* **End-to-End (E2E) Tests:** **`Playwright`** (verifying critical user flows, keyboard events, and PWA behavior across browsers).

---

## 3. Local Development & Testing Guardrails

To keep local testing fast and prevent production drift between Local Docker Postgres and Neon:
1. **Pin Postgres Version:** Explicitly pin `image: postgres:18` in `docker-compose.yml` to match Neon's default engine.
2. **Avoid Port Collisions:** Map the Docker Postgres container to host port `5433:5432` so it never conflicts with any host-installed Postgres instance.
3. **Fast, Isolated Test State:** Wrap each `pytest` integration test in a rolled-back transaction (and/or mount the test container's data directory on `tmpfs` in RAM) for sub-millisecond resets.
4. **Extension Discipline:** Only use standard SQL and Neon-supported extensions (e.g., `pgvector`)—never rely on local superuser-only features.
5. **Resource Hygiene:** Cap Docker/WSL2 RAM in `.wslconfig` (e.g., 2–4 GB) and stop containers when running local LLMs or `faster-whisper` on the same machine.

---

## 4. Verification Against Project Axioms

| Axiom | How This Stack Upholds It |
| :--- | :--- |
| **Axiom 1: Genuine Learning Utility Over Novelty** | Prioritizes native browser multi-script typing (`event.code`, `wanakana`, `hangul-js`), deterministic FSRS (`py-fsrs`), and actionable FSRS/drill notifications over flashy frameworks or gimmicky features. |
| **Axiom 2: Scalability & Enterprise Evolution** | Standard PostgreSQL (Neon), decoupled REST/OpenAPI backend, `Protocol`-based swappable adapters, and a static Vue SPA allow scaling to enterprise traffic or adding Capacitor/native mobile clients later without rewrites. |
| **Axiom 3: Distinct Identity** | Vue 3's fine-grained reactivity + custom dual-legend keyboard and speed-sport telemetry support a bespoke Reflex Arena UX rather than a template-driven clone. |
| **Axiom 4: Scope Discipline & Complete-Then-Test** | Single-runtime Python modular monolith + official Vue tooling (`Vite`, `Pinia`, `Vue Router`) eliminates polyglot DevOps overhead and third-party decision fatigue. |
| **Axiom 5: Explicit Permission for Test Changes** | Clear separation of `pytest`, `Vitest`, and `Playwright` suites under `Source-code/Tests/` makes test boundaries explicit and auditable before any modification. |
| **Axiom 6: Verify Baseline Before New Work** | Fast offline Local Docker Postgres + `pytest`/`Vitest` ensures developers can run the full baseline test suite in seconds before starting any new feature. |
