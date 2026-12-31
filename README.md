![Reflexive — Don’t just know the word. Recall it fast.][documentation-public-banner]

<div align="center">

[![Vue 3][Vue]][Vue-url] [![TypeScript][TypeScript]][TypeScript-url] [![Vite][Vite]][Vite-url] [![Python][Python]][Python-url] [![FastAPI][FastAPI]][FastAPI-url] [![PostgreSQL][PostgreSQL]][PostgreSQL-url]

</div>

## What It Is

A multi-script language learning platform that pairs free-form, user-driven immersion with a high-speed typing/vocabulary reflex arena. Learners build vocabulary at their own pace, then push what they've studied into timed sprints that train recall speed as well as recognition — across 10+ writing systems, with a custom in-browser key-mapper so no OS keyboard switching is required.

The concept, scope, and feature set are described in detail in [`Documentation/Foundational/initial Idea.md`][documentation-foundational-initial-idea]. That document is an early concept blueprint, not a finalized spec — the V1 architecture and tech stack are now settled in [`Documentation/Foundational/`][documentation-foundational-readme], while remaining feature proposals are under review in [`Documentation/Proposal/`][documentation-proposal-readme].

## Features

- **Non-linear immersion track** — self-directed vocabulary acquisition, spaced review, sentence/cloze exercises, and media-to-vocabulary tools (lyrics/text extraction, daily culture drills).
- **Reflex arena** — a Quantify/Zetamac-style timed typing sprint across multiple prompt modes (text, image, audio, arithmetic), scoped to studied vocabulary or opened up to the full dictionary.
- **Multi-script input layer** — a QWERTY key-mapper and dual-legend virtual keyboard intended to support typing in multiple native scripts without relying on OS-level IMEs.
- **Accounts & leaderboards** — planned support for guest play, saved progress, and per-language ranked leaderboards.

Feature scope, priority, and technical approach are still being worked out — see the [Documentation][documentation] folder for current thinking.

## Status

>[!NOTE]
> Identity and Track A Stages 1–3.5 are complete for development. Track A’s Spanish Food and drink sentence pilot is in development. Topic lessons still need learner testing. Reflex Arena Stage 4.5 passed locally with the 2,000-member Spanish V2 pool. Staging V2 sprints passed the sampled scoring and recovery checks. Hosted acceptance remains open and blocks Stage 5. See the [implementation index][documentation-implementation-readme].
>
>The project axioms, system architecture, and V1 tech stack are settled, and the shared vocabulary schema is approved.

## Documentation

- [Documentation Index][documentation] — foundational concept docs, implementation notes, and proposals.
- [Source code][source-code-readme] and [Spanish pilot setup][source-code-backend-extra-content-content-pipeline]
- [Arena acceptance][documentation-implementation-arena-acceptance], [deployment checklist][documentation-implementation-arena-deployment] and [data credits][third-party-notices]
- [AGENTS.md][agents] — rules for any AI agent working in this repo.

## Contributors

Reflexive Language Learning App wouldn't be possible without these incredible contributors.

<a href="https://github.com/Reflexive-Language-Learning-App/main-application/graphs/contributors">
  <img src="CONTRIBUTORS.svg" alt="Contributors" width="1000" />
</a>

## License

Application code uses [Apache 2.0][license]. The adapted Spanish vocabulary has a [separate data licence][data-license].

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

<!-- Project links -->
[documentation-public-banner]: Documentation/Public/banner.svg
[documentation-foundational-initial-idea]: Documentation/Foundational/initial%20Idea.md
[documentation-foundational-readme]: Documentation/Foundational/README.md
[documentation-proposal-readme]: Documentation/Proposal/README.md
[documentation]: Documentation/
[documentation-implementation-readme]: Documentation/Implementation/README.md
[source-code-readme]: Source-code/README.md
[source-code-backend-extra-content-content-pipeline]: Source-code/Backend/extra_content/CONTENT_PIPELINE.md
[documentation-implementation-arena-acceptance]: Documentation/Implementation/arena-acceptance.md
[documentation-implementation-arena-deployment]: Documentation/Implementation/arena-deployment.md
[third-party-notices]: THIRD_PARTY_NOTICES.md
[agents]: AGENTS.md
[license]: LICENSE
[data-license]: DATA_LICENSE.md
