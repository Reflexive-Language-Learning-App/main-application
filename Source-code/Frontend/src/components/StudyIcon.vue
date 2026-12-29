<script setup lang="ts">
defineProps<{ name: string }>();
const paths: Record<string, string> = {
  Grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  List: "M4 5h1m4 0h11M4 12h1m4 0h11M4 19h1m4 0h11",
  Table: "M3 4h18v16H3zM3 9h18M3 14h18M10 9v11",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6",
  learn: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  time: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 6v6l4 2",
  family: "M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 20q0-6 7-6t7 6m0-16q6 4 0 8m2 3q4 1 4 5",
  body: "M4 5h16v14H4zM8 12h2l2-4 2 8 2-4h4",
  food: "M4 3v6q3 4 6 0V3M7 3v18M19 21V3q-5 4-5 11h5",
  days: "M3 5h18v16H3zM3 10h18M8 3v4m8-4v4M7 14h2m4 0h2m-8 3h2",
  colors: "M12 3a9 9 0 1 0 0 18c5 0-2-6 4-6q6 0 5-5-1-7-9-7M7 10h.4M11 7h.4M16 8h.4M7 15h.4",
  globe: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M3 12h18M12 3q-8 9 0 18 8-9 0-18",
  pin: "M12 22Q4 14 4 10a8 8 0 0 1 16 0q0 4-8 12M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  chat: "M3 4h18v13H9l-6 4zM8 9h8m-8 4h5",
  music: "M9 17V5l11-2v12M9 17a3 3 0 1 1-6 0 3 3 0 1 1 6 0m11-2a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  bank: "M2 9l10-6 10 6H2m2 11h16M6 12v5m6-5v5m6-5v5",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  bolt: "M14 2 4 14h7l-1 8 10-12h-7z",
  star: "m12 2 3 7 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 4v3",
  bell: "M3 17h18l-3-4V9a6 6 0 0 0-12 0v4zM10 20q2 2 4 0",
  shield: "m12 2 8 3v6q0 7-8 11-8-4-8-11V5zM8 11l3 3 5-5",
  sliders: "M3 7h7m4 0h7M3 17h4m4 0h10M10 4h4v6h-4zM7 14h4v6H7z",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5m0-9v.5",
};
</script>
<template>
  <svg
    width="20"
    height="20"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.7"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path :d="paths[name] ?? paths.learn" />
  </svg>
</template>
