# Project Master Blueprint: Multi-Script Language Reflex & Immersion Platform

> **Context Handoff Note (For New Chat Sessions):** This document is the locked single source of truth for the project. All architecture, feature boundaries, and intentional scope cuts below are finalized. When assisting with implementation, schema design, or coding in a new session, adhere strictly to these specifications and guardrails unless explicitly instructed to revise them.

---

## 1. Core Product Vision & Novelty Summary

**Product Identity:** A full-stack, multi-language learning and typing-reflex platform that pairs **non-linear, user-controlled language acquisition (Track A)** with a **Quantify/Zetamac-inspired high-speed vocabulary and arithmetic reflex arena (Track B)**.

### Where the Genuine Novelty Lives
1. **Closed-Loop Media-to-Sprint Engine:** Users upload their own songs or paste articles (**Lyric & Text Lab**) or complete **Daily Regional News/Culture Drills**, then immediately push those extracted words into a 30–180 second timed speed-typing arena.
2. **Quantify-Style Multi-Modal Reflex Trainer:** Combines customizable prompt modalities (`Text/Synonym Clue`, `Visual Image`, `Audio Clip`, `Target-Language Arithmetic`), target-script character-length filters (e.g., `2–4` characters like Japanese `かさ` for *"umbrella"*), and zero-latency auto-advance into a `Seconds / Word` speed sport—serving both **learners** (locked to studied words) and **native speakers / challengers** (full dictionary mode).
3. **Embedded `event.code` QWERTY Key-Mapper + Dual-Legend Virtual Keyboard:** Intercepts physical English QWERTY keystrokes to type 10 distinct writing systems (including Japanese Romaji/Kana IME, Korean Hangul syllable assembly, Hindi/Tamil Indic scripts, Cyrillic, and RTL Arabic) alongside a live visual keycap guide—eliminating OS keyboard-switching friction while training touch-typing speed.

### Strict Scope Guardrails (Intentional Cuts — Do Not Re-Add)
* **No Fake Exam Guarantees:** No "JLPT / TOPIK / DELE Pass Readiness" claims. Progress is measured honestly via **Corpus Frequency Coverage Tiers** (`Core 500`, `Everyday 1,500`, `Fluent 3,500`, `Native / Literary 8,000+`).
* **No Flashing Working-Memory Games:** Flashing word / flashing jumble modes (1–3s timers) are cut because they test human digit-span RAM rather than language fluency and break continuous typing rhythm.
* **No Live LLM Dictionary Lookups:** Static vocabulary, sentences, and linguistic metadata are seeded from open corpora; GenAI runs strictly asynchronously for extraction, cultural synthesis, memory hooks, and mistake explanations.
* **No Voice Mode in Timed Sprints:** Microphone/STT latency breaks speed-sprint flow; speaking practice stays exclusively in Track A's Pronunciation Studio.
* **No Live Community Chat:** Cut to avoid empty-room syndrome and moderation/spam overhead. Replaced by an optional asynchronous **Public Deck Toggle + Upvotes** on Lyric/Culture decks.
* **BYOK (Bring Your Own Key) Deferred:** Monetization/key-sharing decisions are postponed until core functionality is complete.

---

## 2. Two-Tier Language & Input Architecture

| Tier | Languages Covered | Capabilities & Technical Rules |
| :--- | :--- | :--- |
| **Tier 1: Flagship 10 Languages** *(Full Track A + Track B Reflex Arena)* | **Latin + Diacritics:** Spanish (`es-ES`/`es-MX`), French (`fr-FR`), German (`de-DE`), Portuguese (`pt-BR`)<br>**East Asian:** Japanese (`ja-JP`), Korean (`ko-KR`)<br>**Indic:** Hindi (`hi-IN`), Tamil (`ta-IN`)<br>**Cyrillic & RTL:** Russian (`ru-RU`), Arabic (`ar-SA`/`ar-EG`) | • Pre-seeded top 5,000 frequency words + Tatoeba sentences + `edge-tts` neural audio + 5–8 cached images per concrete visualizable noun.<br>• Full `event.code` QWERTY key-binding (`simple-keyboard-layouts`) + dual-legend virtual keyboard.<br>• Script engines: `wanakana` (Japanese Romaji $\rightarrow$ Kana IME + Direct JIS Kana toggle), `hangul-js` (Korean jamo $\rightarrow$ syllable block composition), Unicode combining matras (Hindi/Tamil), `dir="rtl"` (Arabic). |
| **Tier 2: Extended 25+ Languages** *(Track A Immersion Only)* | Space-delimited languages from open corpora (Italian, Dutch, Polish, Turkish, Indonesian, Vietnamese, Swedish, Ukrainian, Greek, etc.) | • Lazy-seeded on first user selection from `FrequencyWords` + `Tatoeba` + `edge-tts`.<br>• Full access to Track A (Smart Queue, Lyric/Text Lab, Daily Culture Drills, Cloze Reader, Sentence Jumbler).<br>• Reflex Arena locked with a clear UI badge until verified keyboard maps are added. |

---

## 3. Complete Feature Specification & Enterprise Scale Path

### Track A: Dynamic Immersion & Acquisition (Untimed, User-Driven)

| ID | Feature | Core Implementation & Rationale | Enterprise-Scale Upgrade (Post-V1) |
| :--- | :--- | :--- | :--- |
| **A1** | **Onboarding & Interactive Script Primer** | • 10-question adaptive placement check to set starting frequency rank.<br>• Interactive alphabet/kana/hangul/varnamala grid with pre-generated `edge-tts` `.mp3` clips (`~5 KB` each) for 0ms offline audio playback. | • Canvas-based **handwriting & stroke-order recognition** for Kanji, Hangul, and Arabic.<br>• Item Response Theory (IRT) diagnostic placement. |
| **A2** | **Goal-Based Focus Tracks & FSRS Smart Queue** | • Replaces rigid linear trees with open Focus Tracks (*Core Survival*, *Fluency & News*, *Culture & Media*, *Mastery & Native Speed*).<br>• Powered by **`py-fsrs` / `ts-fsrs`**: dynamically builds sessions (`40%` due reviews + `30%` slow Reflex Arena words + `30%` fresh discovery). | • Per-user **FSRS parameter optimizer** (`fsrs-rs`) training custom memory-decay weights from individual review logs.<br>• Offline-first IndexedDB + CRDT sync. |
| **A3** | **Dual-Coded Learn Batches** | • Introduces 5–8 words per batch with target script, reading/romanization, `0.75x / 1.0x` neural audio, example sentence, and concrete visual image (for `is_visualizable = true` words). | • Dynamic **morphological & radical breakdown** highlighting roots, prefixes, and inflections. |
| **A4** | **Chunked Sentence Jumbler** | • Queries Tatoeba bilingual pairs (4–8 words) containing studied words, splits into syntactic chunks (`[The boy]` `[is eating]` `[an apple]`), and validates reconstructed order. | • Dependency-tree chunking (**spaCy / Stanza**) supporting arbitrary user-imported sentences and multiple valid grammatical orders. |
| **A5** | **Contextual Cloze Reader** | • Masks target words inside Tatoeba sentences or public-domain Wikipedia/news snippets with POS- and length-matched distractors (or direct typing) for B1–C2 contextual mastery. | • **Graded Reading Engine** dynamically selecting or adapting articles to the user's exact $i+1$ comprehension threshold (95% known, 5% target). |
| **A6** | **Pronunciation Studio (Voice Mode)** | • Dedicated speaking practice using browser `SpeechRecognition` + Levenshtein/phonetic similarity scoring (isolated from timed sprints). | • **Phoneme-level acoustic scoring** (Whisper forced-alignment / Wav2Vec2) pinpointing exact mispronounced syllables and pitch accent. |
| **A7** | **Lyric & Text Lab (Media $\rightarrow$ GenAI)** | • User uploads `.mp3` (vocal transcription + timestamps via `faster-whisper`) or pastes lyrics/article text.<br>• GenAI extracts `8–12` standout words, `2–4` cultural/idiomatic line notes, and `5` cloze questions, with a 1-click **"Push to Reflex Arena"** action.<br>• Includes **3 bundled royalty-free sample songs** for instant zero-upload demos. | • **Demucs** vocal-stem separation prior to transcription + YouTube/podcast URL ingestion with karaoke-synced lyric playback. |
| **A8** | **Daily Regional News & Culture Micro-Drill** | • Daily background cron (`APScheduler`) fetches regional news/culture per `locale_code` (`en-GB` vs. `en-US`, `es-MX` vs. `es-ES`), displaying explicit country/region badges.<br>• Generates 3 cached difficulty variants (`A1–A2`, `B1–B2`, `C1–C2`) with a 15-question pool (10 served per user, swapping seen words) and a **30-day rolling non-repeat topic/vocab log**. | • Personalized **Vector-Search News Recommender** (`pgvector`) matching daily articles to user hobbies and due FSRS vocabulary. |

---

### Track B: The Reflex Arena (Quantify-Inspired Speed Trainer)

| ID | Feature | Core Implementation & Rationale | Enterprise-Scale Upgrade (Post-V1) |
| :--- | :--- | :--- | :--- |
| **B1** | **Pre-Sprint Customizer** | • **4 Toggleable Modalities:** `Text/Synonym Clue -> Type Target`, `Image -> Type Target`, `Audio -> Type Target`, `Arithmetic -> Type Target`.<br>• **Target-Script Char Length Range:** e.g., `2–4` vs. `5–8` chars (measured on native script).<br>• **Word Pool Toggle:** `Learned & Unlocked`, `Full Dictionary` (native/challenger mode using target-language synonym clues), or `Song / Custom Decks`.<br>• **Timer:** `30s`, `60s`, `120s`, `180s`. | • Seeded **shareable challenge links** allowing friends to race the exact same 60-word sequence. |
| **B2** | **Target-Language Arithmetic Mode** | • Deterministic number-to-word generator (`num2words` / custom rules) producing `Digit -> Word` (`15` $\rightarrow$ `じゅうご`) and `Target Math -> Word` (`はち + なな` $\rightarrow$ `じゅうご`) with zero DB overhead. | • Audio-only rapid mental math (`Hear "hachi + nana" -> Type "juugo"`) plus currency, time, and date sprints. |
| **B3** | **In-Browser QWERTY Key-Mapper & Visual Guide** | • Intercepts physical `event.code` keystrokes via `simple-keyboard-layouts` JSON.<br>• Displays dual-legend keycaps (`Q` + `た`) highlighting live on `keydown` with a Beginner / Compact / Hidden toggle.<br>• Falls back cleanly to native OS keyboard on mobile viewports. | • **Per-Key Latency & Error Heatmaps** measuring inter-keystroke intervals in milliseconds to suggest targeted finger/character drills. |
| **B4** | **Zero-Latency Sprint Engine & Anti-Repetition** | • Pre-fetches the entire sprint batch (60 words + image URLs + audio blobs) on `Play` for 0ms transitions.<br>• Instant auto-advance on exact match (`Tab` to skip).<br>• Rotates across `5–8` cached Pixabay/Unsplash/OpenMoji images per visualizable word (excluding the user's last 3 seen `image_ids`) + 12-word intra-sprint cooldown. | • **Real-Time Multiplayer 1v1 Arena** (WebSockets + Redis PubSub) with ELO matchmaking and anti-cheat keystroke cadence verification. |
| **B5** | **Post-Sprint Telemetry & AI Memory Hook** | • Logs `Score`, `Seconds / Word`, `Accuracy %`, and per-word reaction latency (`ms`) back into Track A FSRS.<br>• Optional GenAI debrief weaving `3–5` missed/slow words into a 2-sentence mnemonic story. | • Longitudinal **Fluency Velocity Curves** forecasting milestone dates from recall-latency decay. |

---

### Track C: Account Handling, Ranked Leaderboards & Social Layer

| ID | Feature | Core Implementation & Rationale | Enterprise-Scale Upgrade (Post-V1) |
| :--- | :--- | :--- | :--- |
| **C1** | **Account Handling & Guest Flow** | • **Supabase Auth** (Google OAuth + Email/Password; up to 50k free MAUs).<br>• **Guest / Try-First Mode:** Visitors can run a 30s/60s Reflex Sprint or explore the Script Primer without logging in, then sign in to save scores, streaks, and FSRS state.<br>• Profile stores `username`, `native_language`, `active_target_locale`, `daily_xp_goal`, `current_streak`, and `keyboard_guide_enabled`. | • Institutional/classroom SSO (SAML/OAuth), teacher dashboards, and multi-device session management. |
| **C2** | **Language-Specific Ranked Leaderboards** | • **Standardized "Ranked 60s Sprint" Preset:** Fixed 60s timer, standard `Top 2,000` frequency pool, 3 core modalities (`Text`, `Image`, `Audio`) so all ranked entries compete under identical rules.<br>• **Two Tabs per Language:** (1) **Global All-Time / Weekly High Score** (`Score` + `Sec/Word` tie-breaker) and (2) **Most Improved / Streak** (`Sec/Word` delta over 7 days, motivating learners alongside native speakers).<br>• **Backend Anti-Cheat Check:** Validates $\text{score} \times 250\text{ms} \le \text{sprint\_duration\_ms}$ and server-side session token timing before persisting ranked scores. | • Seasonal leagues/divisions (Bronze $\rightarrow$ Grandmaster), bracketed leaderboards by character-length tier, and automated keystroke anomaly detection. |
| **C3** | **Optional Public Decks (No Live Chat)** | • Simple `is_public` boolean toggle + upvote counter on **Lyric Lab** and custom culture decks (`Top Community Decks`), providing asynchronous social value without chat moderation overhead. | • Curated community marketplace with creator profiles, reporting/moderation queues, and forked deck versioning. |

---

## 4. GenAI Architecture (4 Asynchronous Jobs & Provider Adapter)

**85% of the application is deterministic (zero LLM calls).** GenAI is strictly isolated behind a swappable `LLM_PROVIDER` adapter in FastAPI (`local_ollama` vs. `cloud_api`) outputting Pydantic-validated JSON for 4 async jobs:

1. **Lyric & Text Lab Extraction:** Raw lyrics/text $\rightarrow$ `8–12` vocab items, `2–4` cultural/idiomatic notes, `5` cloze questions.
2. **Daily Regional News & Culture Worker:** News/culture snippets + 30-day excluded topic list $\rightarrow$ `15` regional questions (`A1–A2`, `B1–B2`, `C1–C2`).
3. **Post-Sprint Memory Hook:** `3–5` missed/slow sprint words $\rightarrow$ 2-sentence mnemonic story.
4. **On-Demand Grammar Mistake Card:** Expected vs. user answer on failed Jumble/Cloze $\rightarrow$ 2-sentence rule explanation (cached permanently on `sentence_id`).

* **Model Selection Status (Deferred, Hardware Baseline Locked):**
  * **Local Option (RTX 5060 8GB VRAM, targeting $\le 65\%$ / $\le 5.2\text{ GB}$ utilization):** `Qwen 2.5 3B` / `Qwen 3 4B` or `Gemma 3 4B` (`Q4_K_M` via Ollama, `~2.2–3.8 GB` VRAM) running alongside `faster-whisper-small` (`~1.2 GB` VRAM), optionally QLoRA fine-tuned on strict JSON extraction.
  * **Cloud Option:** Free-tier hosted API (Google AI Studio / Groq) for 24/7 deployment and web-search grounding on the daily cron worker.

---

## 5. Tech Stack & Cost Architecture ($0/Month Development & Demo Tier)

| Layer | Selected Stack | Purpose & Free-Tier Fit |
| :--- | :--- | :--- |
| **Frontend** | **Next.js (React) + TypeScript + Tailwind CSS** | Client-side timer loop, `event.code` key-mapper, `simple-keyboard-layouts`, `wanakana`, `hangul-js`, `<audio>` timestamp sync. Hosted on **Vercel** ($0). |
| **Backend & Worker** | **FastAPI (Python 3.11+) + APScheduler** | Async REST API, `py-fsrs`, `faster-whisper`, `edge-tts`, daily regional news cron. Hosted on **Render** or **Hugging Face Spaces (16GB CPU Docker)** ($0). |
| **Database & Auth** | **PostgreSQL + Supabase Auth** | Relational schema for FSRS, anti-repetition image logs, ranked leaderboards, and OAuth/email auth. **Supabase Free Tier** ($0). |
| **Object Storage** | **Cloudflare R2** (or Supabase Storage) | Pre-generated `edge-tts` `.mp3` clips + cached Pixabay thumbnails (**R2 free tier**: 10 GB storage, $0 egress). |
| **Data & Media Sources** | **`wordfreq` + `Kaikki.org` + `Tatoeba` + `edge-tts` + Pixabay API + Unsplash API + OpenMoji** | Automated Python ETL seeder (`seed_language.py`) with zero recurring SaaS costs. |

---

## 6. Core PostgreSQL Schema (10 Foundation Tables)

1. `profiles` — `id (FK auth.users)`, `username (unique)`, `native_language`, `active_target_locale`, `daily_xp_goal`, `current_streak`, `keyboard_guide_enabled`, `created_at`
2. `languages` — `code (PK)`, `name`, `tier (1|2)`, `direction (ltr|rtl)`, `keyboard_layout_json`, `ime_type`
3. `vocabulary` — `id`, `language_code`, `target_word`, `reading`, `romanization`, `english_meaning`, `target_synonym_clue`, `char_length`, `frequency_rank`, `pos`, `is_visualizable`, `accepted_answers (JSONB)`, `audio_url`
4. `word_images` — `id`, `word_id`, `image_url`, `style_tag`, `source_attribution`
5. `sentences` — `id`, `language_code`, `target_sentence`, `english_translation`, `chunks_json`, `difficulty_tier`, `cached_grammar_note`
6. `user_word_progress` — `user_id`, `word_id`, `fsrs_state`, `stability`, `difficulty`, `due_at`, `avg_reflex_ms`, `last_seen_image_ids (JSONB)`
7. `sprint_runs` — `id`, `user_id`, `language_code`, `is_ranked (BOOL)`, `config_json`, `score`, `sec_per_word`, `accuracy`, `missed_word_ids`, `ai_memory_hook`, `created_at` *(indexed on `(language_code, is_ranked, score DESC, sec_per_word ASC)` for leaderboards)*
8. `user_custom_decks` — `id`, `user_id`, `source_type (lyric|text)`, `title`, `raw_text`, `extracted_vocab_ids`, `cultural_notes_json`, `quiz_json`, `is_public (BOOL)`, `upvotes`
9. `daily_culture_drills` — `id`, `locale_code`, `region_label`, `difficulty_tier`, `drill_date`, `topic_slug`, `header_image_url`, `questions_json`
10. `daily_topic_history` — `id`, `locale_code`, `topic_slug`, `used_vocab_ids`, `drill_date` *(enforces 30-day non-repetition)*

---

## 7. Critical Engineering Guardrails & Build Order

### Non-Negotiable Technical Details
* **Unicode Normalization (`NFC`):** Normalize both user input and target answers with `.normalize("NFC")` before grading to prevent composed vs. decomposed codepoint mismatches (Japanese dakuten, Korean Hangul, accented Latin).
* **Flexible Answer Grading (`accepted_answers`):** Store valid variants per word (e.g., `["かさ", "傘"]` for Japanese; voweled and unvoweled forms for Arabic Tashkeel).
* **Concrete Visual Filter:** Only attach Pixabay/OpenMoji images to `is_visualizable = true` words so abstract words never show confusing stock photos.
* **Offline/Demo Resilience:** Keep 3 pre-processed sample songs in Lyric Lab and pre-seeded daily drills in Postgres so live presentations never stall on external APIs.

### Recommended Execution Sequence
1. **Milestone 1 (Foundation & ETL):** Create the 10 Supabase PostgreSQL tables, configure Supabase Auth, and build `seed_language.py` to seed Tier 1 languages (`wordfreq`, `Kaikki`, `Tatoeba`, `edge-tts`, Pixabay/OpenMoji).
2. **Milestone 2 (Track B Core):** Build the Reflex Arena UI, Pre-Sprint Customizer, `event.code` QWERTY Key-Mapper + Dual-Legend Keyboard, Number Arithmetic generator, zero-latency sprint loop, and Ranked 60s Leaderboard.
3. **Milestone 3 (Track A Core):** Build the Script Primer, FSRS Smart Queue, Dual-Coded Learn Batches, Chunked Sentence Jumbler, Contextual Cloze Reader, and Pronunciation Studio.
4. **Milestone 4 (GenAI Integration):** Implement the FastAPI `LLM_PROVIDER` adapter, Lyric & Text Lab (`faster-whisper` + extraction), Daily Regional News cron worker, Post-Sprint Memory Hook, and Grammar Mistake Cards.