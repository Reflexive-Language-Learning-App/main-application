# Frontend Readme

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
