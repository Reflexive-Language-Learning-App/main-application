<h1 align="center"><b>Reflexive Language Learning App</b></h1>

<div align="center">

[![Vue 3][Vue]][Vue-url] [![TypeScript][TypeScript]][TypeScript-url] [![Vite][Vite]][Vite-url] [![Python][Python]][Python-url] [![FastAPI][FastAPI]][FastAPI-url] [![PostgreSQL][PostgreSQL]][PostgreSQL-url]

</div>

## What It Is

A multi-script language learning platform that pairs free-form, user-driven immersion with a high-speed typing/vocabulary reflex arena. Learners build vocabulary at their own pace, then push what they've studied into timed sprints that train recall speed as well as recognition — across 10+ writing systems, with a custom in-browser key-mapper so no OS keyboard switching is required.

The concept, scope, and feature set are described in detail in [`Documentation/Foundational/initial Idea.md`](Documentation/Foundational/initial%20Idea.md). That document is an early concept blueprint, not a finalized spec — the V1 architecture and tech stack are now settled in [`Documentation/Foundational/`](Documentation/Foundational/README.md), while the data schema and individual feature specs are still under review in [`Documentation/Proposal/`](Documentation/Proposal/README.md).

## Features

- **Non-linear immersion track** — self-directed vocabulary acquisition, spaced review, sentence/cloze exercises, and media-to-vocabulary tools (lyrics/text extraction, daily culture drills).
- **Reflex arena** — a Quantify/Zetamac-style timed typing sprint across multiple prompt modes (text, image, audio, arithmetic), scoped to studied vocabulary or opened up to the full dictionary.
- **Multi-script input layer** — a QWERTY key-mapper and dual-legend virtual keyboard intended to support typing in multiple native scripts without relying on OS-level IMEs.
- **Accounts & leaderboards** — planned support for guest play, saved progress, and per-language ranked leaderboards.

Feature scope, priority, and technical approach are still being worked out — see the [Documentation](Documentation/) folder for current thinking.

## Status

>[!NOTE]
>Identity & Auth (email sign-up, login, verification, password reset) and Reflex Arena Stages 1–2 are complete. Track A's scheduling core (TA-1/TA-2) is in progress, blocked in part on Reflex Arena Stage 3's vocabulary table. No learner-facing screen is live yet — see [Milestones](../../milestones) for current stage status.
>
>The project axioms, system architecture, and V1 tech stack are settled, while the data model and some feature proposals remain under review.

## Documentation

- [Documentation Index](Documentation/) — foundational concept docs, implementation notes, and proposals.
- [Source Code](Source-code/) — backend, frontend, and test scaffolding.
- [AGENTS.md](AGENTS.md) — rules for any AI agent working in this repo.

## Contributors

Reflexive Language Learning App wouldn't be possible without these incredible contributors.

<a href="https://github.com/Reflexive-Language-Learning-App/main-application/graphs/contributors">
  <img src="CONTRIBUTORS.svg" alt="Contributors" width="1000" />
</a>

## License

Licensed under the [Apache License 2.0](LICENSE).

<!-- MARKDOWN LINKS & IMAGES -->
<!-- https://www.markdownguide.org/basic-syntax/#reference-style-links -->
[Vue]: https://img.shields.io/badge/Vue.js-35495E?logo=vuedotjs&logoColor=4FC08D&style=flat
[Vue-url]: https://vuejs.org/
[TypeScript]: https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white&style=flat
[TypeScript-url]: https://www.typescriptlang.org/
[Vite]: https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white&style=flat
[Vite-url]: https://vitejs.dev/
[Python]: https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white&style=flat
[Python-url]: https://www.python.org/
[FastAPI]: https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white&style=flat
[FastAPI-url]: https://fastapi.tiangolo.com/
[PostgreSQL]: https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white&style=flat
[PostgreSQL-url]: https://www.postgresql.org/
