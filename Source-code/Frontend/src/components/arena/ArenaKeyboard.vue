<script setup lang="ts">
// Glowing dual-legend on-screen keyboard (proposal §10.3). Everything it draws comes
// from the layout: which keys exist, their QWERTY labels, and — via keycapSymbols() —
// the large symbol each key makes. Nothing about ñ, ´ or ¨ is written in this file.
import { computed } from "vue";

import type { Layout, PendingAccent } from "@/lib/arena";
import type { KeyboardMode } from "@/lib/arena/keyboard-mode";
import { keycapSymbols } from "@/lib/arena/legend";
import type { KeyLegend } from "@/lib/arena/types";

const props = defineProps<{
  layout: Layout;
  mode: KeyboardMode;
  /** Codes of keys that are glowing right now (~150 ms after a press). */
  glow?: readonly string[];
  /** An accent key was pressed and awaits a vowel: its cap glows until resolved. */
  pendingAccent?: PendingAccent;
  /** Shift is held: dead keys show their shifted symbol (¨). */
  shift?: boolean;
  /** The key the drill wants next. */
  next?: string | null;
}>();

// Beginner: every key, staggered like a real keyboard. Compact: only the keys that
// differ from plain letters — derived (a key qualifies when it shows a large symbol).
const rows = computed(() =>
  props.layout.rows
    .map((row, index) => ({
      index,
      caps: props.mode === "compact" ? row.filter((cap) => keycapSymbols(props.layout, cap).main !== undefined) : row,
    }))
    .filter((row) => row.caps.length > 0),
);

const ROW_OFFSET = [0, 0.5, 1.25]; // in key widths; ANSI-shaped stagger

// "´ + a e i o u" lines for Compact, built from the compose and dead-key tables.
const hintLines = computed(() => {
  const { layout } = props;
  const label = (code: string) => layout.rows.flat().find((k) => k.code === code)?.label ?? code;
  const lines: string[] = [];
  for (const [code, def] of Object.entries(layout.deadKeys)) {
    lines.push(`${layout.accentGlyphs[def.plain]} + ${Object.keys(layout.compose[def.plain]).join(" ")}`);
    lines.push(
      `Shift + ${label(code)} → ${layout.accentGlyphs[def.shifted]} + ${Object.keys(layout.compose[def.shifted]).join(" ")}`,
    );
  }
  return lines;
});

function symbols(cap: KeyLegend) {
  return keycapSymbols(props.layout, cap);
}
function big(cap: KeyLegend): string {
  const s = symbols(cap);
  return (props.shift ? s.shifted : undefined) ?? s.main ?? cap.label;
}
/** The small QWERTY label, shown only when the large symbol is something else. */
function small(cap: KeyLegend): string | null {
  return symbols(cap).main !== undefined ? cap.label : null;
}
function isDead(cap: KeyLegend): boolean {
  return Object.hasOwn(props.layout.deadKeys, cap.code);
}
function capClass(cap: KeyLegend): string[] {
  const glowing = props.glow?.includes(cap.code);
  const pending = isDead(cap) && !!props.pendingAccent;
  return [
    "relative flex shrink-0 items-center justify-center rounded-md border text-paper select-none transition-colors duration-75",
    glowing || pending ? "border-accent bg-accent text-white" : "border-night-line bg-night-surface-raised",
    pending ? "animate-pulse" : "",
    props.next === cap.code ? "ring-2 ring-night-success" : "",
  ];
}
</script>

<template>
  <!-- `@container` makes 100cqw the width this component actually has, so the keys shrink to fit
       a phone-width card instead of clipping: the widest row is 11.5 key-widths plus 10 gaps (2.5rem). -->
  <div v-if="mode !== 'hidden'" class="@container flex w-full justify-center" role="group" aria-label="On-screen keyboard" data-testid="arena-keyboard">
   <div class="inline-flex flex-col items-start gap-1" style="--k: clamp(1.4rem, calc((100cqw - 2.5rem) / 11.5), 2.75rem)">
    <div
      v-for="row in rows"
      :key="row.index"
      class="flex gap-1"
      :style="{ marginLeft: mode === 'beginner' ? `calc(var(--k) * ${ROW_OFFSET[row.index] ?? 0})` : '0' }"
    >
      <div
        v-for="cap in row.caps"
        :key="cap.code"
        :class="capClass(cap)"
        :style="{ width: 'var(--k)', height: 'var(--k)' }"
        :data-code="cap.code"
        :data-glow="glow?.includes(cap.code) ? 'true' : 'false'"
        :data-pending="isDead(cap) && !!pendingAccent ? 'true' : 'false'"
        :data-next="next === cap.code ? 'true' : 'false'"
      >
        <span class="font-display text-base font-semibold leading-none md:text-lg">{{ big(cap) }}</span>
        <span v-if="small(cap)" class="absolute left-1 top-0.5 text-[0.6rem] leading-none text-night-muted">{{ small(cap) }}</span>
      </div>
    </div>
    <p v-if="mode === 'compact'" class="mt-1 text-xs text-night-muted" data-testid="arena-keyboard-hint">
      <span v-for="line in hintLines" :key="line" class="mr-3 inline-block">{{ line }}</span>
    </p>
   </div>
  </div>
</template>
