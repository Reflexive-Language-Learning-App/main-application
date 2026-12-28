<script setup lang="ts">
import ArenaKeyboard from "@/components/arena/ArenaKeyboard.vue";
import { physical, keyboardView, modes } from "@/lib/immersion/preferences";
import { computed, onUnmounted, onMounted, ref, watch } from "vue";
import { createInputEngine, spanishLayout, specialKeyGuide, toKeyInput } from "@/lib/arena";

const text = defineModel<string>({ required: true });
const props = defineProps<{ label: string; disabled?: boolean; language?: string }>();
const emit = defineEmits<{ start: []; edited: [] }>();
const input = ref<HTMLInputElement>();
const engine = createInputEngine(spanishLayout);
const guide = specialKeyGuide(spanishLayout);
const accent = ref("");
const mapped = computed(() => physical.value === "on");
const glow = ref<string[]>([]);
const shift = ref(false);
let timer: ReturnType<typeof setTimeout>;
onUnmounted(() => clearTimeout(timer));

function clear() {
  engine.reset();
  accent.value = "";
}
function focus() {
  input.value?.focus();
}
defineExpose({ focus, clear });
onMounted(focus);
watch(() => props.disabled, clear);

function toggle() {
  clear();
  physical.value = mapped.value ? "off" : "on";
  focus();
}

// Keep selection, paste and native deletion in the browser. Arena only composes
// the next physical character. Never replace the whole editable field.
function insert(char: string) {
  const el = input.value;
  if (!el || el.disabled) return;
  clear();
  focus();
  const start = el.selectionStart ?? el.value.length;
  const end = el.selectionEnd ?? start;
  if (el.value.length - (end - start) + char.length > el.maxLength) return;
  if (end > start) emit("edited");
  emit("start");
  el.setRangeText(char, start, end, "end");
  text.value = el.value;
}
function onBeforeInput(e: Event) {
  const kind = (e as InputEvent).inputType ?? "";
  if (/^(delete|insertReplacement|insertFrom)/.test(kind)) emit("edited");
}
function keydown(e: KeyboardEvent) {
  if (e.isComposing || e.defaultPrevented) return;
  if (e.key === "Backspace" || e.key === "Delete") emit("edited");
  const key = toKeyInput(e);
  if (!key) return;
  if (e.key.length === 1 || e.key === "Dead") emit("start");
  if (!mapped.value || props.language !== "es") return;
  if (e.code === "Enter" && accent.value) {
    e.preventDefault();
    clear();
    return;
  }
  shift.value = e.shiftKey;
  glow.value = [key.code];
  clearTimeout(timer);
  timer = setTimeout(() => {
    glow.value = [];
  }, 150);
  const dead = Object.hasOwn(spanishLayout.deadKeys, key.code);
  if (!dead && !Object.hasOwn(spanishLayout.chars, key.code) && !(key.code === "Backspace" && accent.value))
    return;
  e.preventDefault();
  if (dead && e.repeat) return;
  engine.handleKey(key);
  if (engine.deletedUnits) emit("edited");
  if (engine.buffer) insert(engine.buffer);
  else if (engine.pendingAccent) accent.value = spanishLayout.accentGlyphs[engine.pendingAccent];
  else clear();
}
</script>

<template>
  <input
    ref="input"
    v-model="text"
    :aria-label="label"
    :lang="language"
    class="w-full rounded-md border border-line bg-transparent px-3 py-2 font-mono text-xl"
    autocomplete="off"
    autocapitalize="off"
    spellcheck="false"
    maxlength="100"
    :disabled="disabled"
    @keydown="keydown"
    @input="
      clear();
      emit('start');
    "
    @blur="clear"
    @keyup="shift = $event.shiftKey"
    @compositionstart="clear"
    @paste="emit('edited')"
    @drop="emit('edited')"
    @beforeinput="onBeforeInput"
    @pointerdown="clear"
  />
  <template v-if="language === 'es'">
    <div class="mt-3 flex items-center justify-between gap-2 text-sm">
      <button
        type="button"
        class="text-accent underline"
        :aria-pressed="mapped"
        :disabled="disabled"
        @click="toggle"
      >
        {{ mapped ? "Arena keys on" : "Use Arena keys" }}
      </button>
      <span role="status" class="text-muted">{{
        accent ? accent + " pending · Backspace cancels" : mapped ? "Physical QWERTY" : "System keyboard"
      }}</span>
      <select
        v-model="keyboardView"
        aria-label="Keyboard guide"
        class="rounded-md border border-line bg-night-surface px-2 py-1"
      >
        <option v-for="m in modes" :key="m">{{ m }}</option>
      </select>
    </div>
    <ArenaKeyboard
      v-if="keyboardView === 'Full' && mapped"
      :layout="spanishLayout"
      mode="beginner"
      :pending-accent="accent ? engine.pendingAccent : null"
      :glow="glow"
      :shift="shift"
    />
    <div v-if="keyboardView !== 'Hidden'" class="my-4 flex flex-wrap justify-center gap-3">
      <span v-for="g in guide" :key="g.char" class="flex flex-col items-center gap-1">
        <button
          type="button"
          :aria-label="g.char"
          class="flex min-w-14 flex-col items-center rounded border border-line px-2 py-2"
          :disabled="disabled"
          @click="insert(g.char)"
        >
          <strong>{{ g.char }}</strong>
        </button>
        <kbd v-if="mapped" class="text-xs text-muted">{{
          g.steps.map((s) => (s.shift ? "Shift+" : "") + s.label).join(" → ")
        }}</kbd>
      </span>
    </div>
  </template>
</template>
