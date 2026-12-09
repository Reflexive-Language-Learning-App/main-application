# Frontend Readme

<div align="center" >
  
![Vue.js](https://img.shields.io/badge/Vue.js_3.5-4FC08D?style=for-the-badge&logo=vuedotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript_5-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite_6-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS_4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Pinia](https://img.shields.io/badge/Pinia-FFD859?style=for-the-badge&logo=vuedotjs&logoColor=black)

</div>

Vue 3 (`<script setup>` + TypeScript) SPA/PWA built with Vite. See [`Documentation/Foundational/architecture.md`](../../Documentation/Foundational/architecture.md) (frontend shape) and [`Documentation/Foundational/tech_stack.md`](../../Documentation/Foundational/tech_stack.md) (concrete packages: Pinia, Vue Router, Tailwind, `vite-plugin-pwa`, the multi-script input libraries).

```
src/
  router/          routes (router/index.ts), the one auth guard (guards.ts),
                   route `meta` types (route-meta.d.ts), post-login redirect
  store/           Pinia; auth.ts holds session state (index.ts stays empty)
  layouts/         AuthLayout (centred card), AppLayout (header + outlet)
  views/           one folder per area: marketing, identity, home, settings, not-found
  lib/api/         fetch wrapper (client.ts) + typed /api/identity/* calls
  lib/validation/  zod schemas for the identity forms
  composables/     reactive logic layer (e.g. useKeyMapper, useSprintEngine) — not started
  style.css        Tailwind v4 import + design tokens (@theme)
  App.vue          root shell
  main.ts          app bootstrap
```

The Identity & Auth screens (intro, login, register, forgot/reset password, verify email, home, settings) are in place. Only `register`, `login` and `logout` call live backend routes today; password reset and email verification are wired against the committed wire contract and will 404 until Stages 4–5 ship. There is no `GET /users/me` yet (Stage 6), so a hard refresh drops the session state to "unknown" and sends you back to `/auth/login` even if the cookie is still valid — a known gap documented in `store/auth.ts`.

Copy `.env.example` to `.env` to point the app at a backend other than `http://localhost:8000`. The script-engine libraries (`wanakana`, `hangul-js`, the keyboard-layout JSON maps) aren't wired in yet; they're added with the Implementation stage that first needs them.

Before adding a view or composable: confirm `Tests/Frontend` passes (`npm run test:unit` from `Source-code/Frontend`), per [Axiom 6](../../Documentation/Foundational/project_axioms.md).
