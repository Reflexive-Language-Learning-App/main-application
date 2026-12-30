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

The server-backed sprint at `/app/arena` requires sign-in and the [Spanish release](../Backend/extra_content/ARENA_V2.md). Confirm accessible [data credits](../../THIRD_PARTY_NOTICES.md) before public launch.

Choose Unranked (30 or 60 seconds) or Ranked (60 seconds, verified email required). The countdown precedes begin. Local grading continues while the client refills the buffer. If it empties, the timer continues during reconnection.

The client retries transient errors after 1, 2, 4 and 8 seconds. It retains pending results in memory and, when available, account-scoped local storage. Recovery checks a 24-hour expiry. New submissions must arrive by 60 seconds after the scheduled finish. An already saved result can be replayed later by its owner.

The lobby offers Beginner, Compact and Hidden keyboard previews. Separate cards explain ñ, accented vowels and ü. Results show Typing Accuracy and Avg. Solve Time for solved prompts. A dash indicates unavailable feedback. Needs Review includes skips and the final unfinished prompt without a timeout penalty. Solved and All Words retain encounter order. Study Deck writes are deferred. See [local checks](../../Documentation/Implementation/arena-acceptance.md#local-regression).

Copy `.env.example` to `.env` to point the app at a backend other than `http://localhost:8000`. The script-engine libraries (`wanakana`, `hangul-js`, the keyboard-layout JSON maps) aren't wired in yet; they're added with the Implementation stage that first needs them.

Before adding a view or composable: confirm `Tests/Frontend` passes (`npm run test:unit` from `Source-code/Frontend`), per [Axiom 6](../../Documentation/Foundational/project_axioms.md).

## Arena module boundaries

Import Arena helpers through `@/lib/arena`. Session orchestration and keyboard listeners live in `src/composables/arena`. Components own presentation and the engine owns gameplay rules.

## Installed app

Run `npm run build` and then `npm run preview` in this directory. Open
`http://localhost:4173` and install from the browser menu. Allow that origin
in the backend for authenticated preview. Development mode skips worker registration.

Deploy `dist/` at the HTTPS origin root. Serve static files directly, revalidate
`sw.js` and `index.html`, and rewrite application routes to `index.html`.
Keep API paths separate. New workers wait for open tabs and app windows to close.

Only public assets and a reconnect page are precached. After the first online
visit, close the app, disconnect, and reopen it. Reconnect and choose Try again
to return to the requested URL. Lessons and account actions require a connection.

Vertical overscroll is suppressed on supported browsers. Installed windows
also cancel ordinary reload shortcuts where supported outside Arena. Use
Settings → About → Reload app for manual recovery.

After a production build run `node ../Tests/check-pwa.mjs`. Supporting
launchers can show Resume lesson, Review, Topic library and Reflex Arena.
Resume opens the newest unfinished Spanish topic, or the library if none
is eligible. Arena opens the lobby. The ordinary icon opens Home.
The operating system controls shortcut visibility and manifest refresh.

## Search and link previews

Set `VITE_SITE_URL` (for example `https://your-domain.example`) when building
to emit the canonical address, `og:url`, `og:image` and `sitemap.xml`. On
Vercel the production domain is used if the variable is unset.
