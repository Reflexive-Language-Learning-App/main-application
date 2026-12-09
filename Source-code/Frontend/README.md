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
  router/          Vue Router routes (none yet)
  store/           Pinia setup; per-domain stores land with their features
  composables/     reactive logic layer (e.g. useKeyMapper, useSprintEngine) — not started
  App.vue          root shell
  main.ts          app bootstrap
```

No view, composable, or store beyond the empty shell exists yet — this is scaffolding only, not a feature (Axiom 4). Tailwind, `vite-plugin-pwa`, and the script-engine libraries (`wanakana`, `hangul-js`, the keyboard-layout JSON maps) aren't wired in yet; they're added with the Implementation stage that first needs them rather than pre-installed here.

Before adding a view or composable: confirm `Tests/Frontend` passes (`npm run test:unit` from `Source-code/Frontend`), per [Axiom 6](../../Documentation/Foundational/project_axioms.md).
