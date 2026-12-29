<script setup lang="ts">
import { computed, ref } from "vue";
import Icon from "@/components/StudyIcon.vue";
import type { Catalogue, Topic } from "@/lib/api/lessons";
import { libraryView as mode, views } from "@/lib/immersion/preferences";

const props = defineProps<{ data: Catalogue; busy: boolean }>();
defineEmits<{ open: [topic: Topic] }>();
const section = ref("Start here");
const group = ref("");
const query = ref("");
const filter = ref("All");
const order = ref("Suggested");
const reverse = ref(false);
const search = ref<HTMLInputElement>();
const icons = ["family", "globe", "pin", "learn", "chat", "music", "bank"];
const colors = ["#b4a6ff", "#67dfcd", "#ffb68a", "#89bcff", "#f29aca", "#ffd279", "#82dbff"];
const shortcuts = ["Start here", "In progress", "All topics"];
const topics = computed(() => props.data.topics.filter((t) => t.path.length));
const categories = computed(() => [...new Set(topics.value.map((t) => t.path[0]))]);
const groups = computed(() => [
  ...new Set(topics.value.filter((t) => t.path[0] === section.value).map((t) => t.path[1])),
]);
const common = computed(() => props.data.topics.find((t) => t.key === "common"));
const continuing = computed(() =>
  props.data.continuing
    .map((k) => props.data.topics.find((t) => t.key === k && t.remaining))
    .filter((t): t is Topic => !!t),
);
const norm = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
const needle = computed(() => norm(query.value.trim()));
const title = computed(() => (needle.value ? "Search results" : section.value));
const progress = (t: Topic) => (t.total ? Math.round((100 * (t.total - t.remaining)) / t.total) : 0);
function icon(t: Topic) {
  if (t.starter) return t.key;
  const byGroup: Record<string, string> = {
    "Food and drink": "food",
    Wellbeing: "body",
    Time: "time",
    Home: "Grid",
    Description: "colors",
    Money: "bank",
    Education: "learn",
    People: "family",
    Travel: "pin",
  };
  return byGroup[t.path[1]] ?? icons[categories.value.indexOf(t.path[0])] ?? "learn";
}
function preview(t: Topic) {
  const terms = t.terms ?? [];
  const hits = terms.filter((pair) => norm(pair.join(" ")).includes(needle.value));
  return hits.length && needle.value
    ? hits
        .slice(0, 2)
        .map(([es, en]) => es + " · " + en)
        .join(" / ")
    : terms
        .slice(0, 3)
        .map(([es]) => es)
        .join("  ·  ") ||
        t.path[1] ||
        "By frequency";
}
function status(t: Topic) {
  if (!t.total) return "Coming soon";
  if (!t.remaining) return "Studied";
  return continuing.value.includes(t) ? "Resume" : t.remaining < t.total ? "Continue" : "Start";
}
function select(name: string) {
  section.value = name;
  query.value = group.value = "";
  filter.value = "All";
}
function sort(name: string) {
  reverse.value = name === order.value && !reverse.value;
  order.value = name;
}
const results = computed(() => {
  const q = needle.value;
  let rows = topics.value;
  if (q) {
    rows = rows.filter((t) => norm([t.title, ...t.path, ...(t.terms ?? []).flat()].join(" ")).includes(q));
  } else if (section.value === "Start here") {
    rows = rows.filter((t) => t.starter);
    if (common.value) rows.push(common.value);
  } else if (section.value === "In progress") {
    rows = props.data.topics.filter(
      (t) => continuing.value.includes(t) || (t.remaining && t.remaining < t.total),
    );
  } else if (section.value !== "All topics") {
    rows = rows.filter((t) => t.path[0] === section.value && (!group.value || group.value === t.path[1]));
  }
  return rows
    .filter(
      (t) =>
        filter.value === "All" ||
        (filter.value === "Available"
          ? t.remaining
          : filter.value === "Studied"
            ? t.total && !t.remaining
            : !t.total),
    )
    .sort((a, b) => {
      const delta =
        order.value === "Topic"
          ? a.title.localeCompare(b.title)
          : order.value === "Words"
            ? b.total - a.total
            : order.value === "Due"
              ? b.due - a.due
              : order.value === "Progress"
                ? progress(b) - progress(a)
                : Number(!a.total) - Number(!b.total);
      return reverse.value ? -delta : delta;
    });
});
function navigate(e: KeyboardEvent) {
  const target = e.target;
  if (!(target instanceof HTMLButtonElement) || !e.key.startsWith("Arrow")) return;
  const parent = target.closest("nav,.grid,.list,tbody,.groups,.switch");
  if (!parent) return;
  const items = Array.from(parent.querySelectorAll("button:enabled")) as HTMLButtonElement[];
  const vertical = e.key === "ArrowUp" || e.key === "ArrowDown";
  const width =
    parent.classList.contains("grid") && vertical
      ? getComputedStyle(parent).gridTemplateColumns.split(" ").length
      : 1;
  const offset = ["ArrowUp", "ArrowLeft"].includes(e.key) ? -width : width;
  e.preventDefault();
  items[items.indexOf(target) + offset]?.focus();
}
function back() {
  if (query.value) query.value = "";
  else if (group.value) group.value = "";
  else select("Start here");
}
defineExpose({ back });
</script>
<template>
  <div
    class="library"
    @keydown="navigate"
    @keydown.slash="
      (e) => {
        if (e.target !== search) {
          e.preventDefault();
          search?.focus();
        }
      }
    "
  >
    <nav aria-label="Topic library">
      <button
        v-for="(s, i) in shortcuts"
        :key="s"
        :aria-pressed="!needle && section === s"
        @click="select(s)"
      >
        <Icon :name="['star', 'time', 'Grid'][i]" />{{ s }}
      </button>
      <p class="eyebrow">Categories</p>
      <button
        v-for="(s, i) in categories"
        :key="s"
        :aria-pressed="!needle && section === s"
        @click="select(s)"
      >
        <Icon :name="icons[i]" :style="{ color: colors[i] }" />{{ s }}
      </button>
      <button
        v-if="common"
        class="common"
        :disabled="busy || !common.remaining"
        @click="$emit('open', common)"
      >
        <Icon name="bolt" />Most common words
      </button>
    </nav>
    <div class="min-w-0">
      <div v-if="continuing[0] && title === 'Start here'" class="resume">
        <Icon name="time" /><span
          >Continue learning <b>{{ continuing[0].title }}</b></span
        >
        <button class="primary" :disabled="busy" @click="$emit('open', continuing[0])">
          Resume <Icon name="arrow" />
        </button>
      </div>
      <div class="tools">
        <label
          ><Icon name="search" /><input
            ref="search"
            v-model="query"
            type="search"
            placeholder="Search topics, Spanish or English"
            aria-label="Search topics and vocabulary"
            @input="filter = 'All'"
          /><kbd>/</kbd></label
        >
        <select v-model="filter" aria-label="Availability">
          <option value="All">All statuses</option>
          <option>Available</option>
          <option>Studied</option>
          <option>Coming soon</option>
        </select>
        <div class="switch">
          <button
            v-for="v in views"
            :key="v"
            :title="v"
            :aria-label="v"
            :aria-pressed="mode === v"
            @click="mode = v"
          >
            <Icon :name="v" />
          </button>
        </div>
      </div>
      <header>
        <h2>{{ title }}</h2>
        <span>{{ results.length }} {{ results.length === 1 ? "topic" : "topics" }}</span>
        <select v-model="order" aria-label="Sort topics" @change="reverse = false">
          <option>Suggested</option>
          <option value="Topic">Name A–Z</option>
          <option>Words</option>
          <option>Progress</option>
          <option>Due</option>
        </select>
      </header>
      <div v-if="groups.length && !needle" class="groups">
        <button v-for="g in ['', ...groups]" :key="g" :aria-pressed="group === g" @click="group = g">
          {{ g || "All" }}
        </button>
      </div>
      <div v-if="!results.length" class="empty">
        <h3>
          {{
            section === "In progress" && !needle && filter === "All"
              ? "No unfinished topics"
              : "No matching topics"
          }}
        </h3>
        <button @click="select('All topics')">Browse all topics →</button>
      </div>
      <div v-else-if="mode === 'Table'" class="scroll">
        <table>
          <thead>
            <tr>
              <th v-for="s in ['Topic', 'Words', 'Progress', 'Due']" :key="s">
                <button @click="sort(s)">
                  {{ s }} {{ order === s ? (reverse !== (s === "Topic") ? "↑" : "↓") : "↕" }}
                </button>
              </th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="t in results" :key="t.key">
              <td>
                <button :disabled="busy || !t.remaining" @click="$emit('open', t)">{{ t.title }}</button>
              </td>
              <td>{{ t.total || "—" }}</td>
              <td>{{ t.total ? progress(t) + "%" : "—" }}</td>
              <td>{{ t.due || "—" }}</td>
              <td>{{ status(t) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else :class="mode.toLowerCase()">
        <button
          v-for="(t, i) in results"
          :key="t.key"
          :disabled="busy || !t.remaining"
          :style="{
            '--tint': colors[(t.starter ? i : Math.max(0, categories.indexOf(t.path[0]))) % colors.length],
          }"
          class="topic"
          @click="$emit('open', t)"
        >
          <span class="tile"><Icon :name="icon(t)" /></span>
          <span class="copy"
            ><strong>{{ t.title }}</strong
            ><small>{{ preview(t) }}</small></span
          >
          <span v-if="t.total" class="meter">
            <small>{{ t.total - t.remaining }} / {{ t.total }} introduced</small>
            <progress :value="t.total - t.remaining" :max="t.total" />
          </span>
          <span class="action">{{ status(t) }} <Icon v-if="t.remaining" name="arrow" /></span>
        </button>
      </div>
    </div>
  </div>
</template>
<style scoped>
.library {
  display: grid;
  grid-template-columns: 255px minmax(0, 1fr);
  gap: 42px;
  align-items: start;
}
nav {
  background: #19203d;
  border: 1px solid #30395d;
  border-radius: 18px;
  padding: 14px;
}
nav button,
.tools,
.tools label,
header,
.resume,
.action,
.groups,
.switch {
  display: flex;
  align-items: center;
  gap: 12px;
}
nav button {
  padding: 14px 12px;
  border-radius: 10px;
  width: 100%;
  font-size: 14px;
  color: #c7cde7;
  text-align: left;
}
nav button[aria-pressed="true"],
.groups button[aria-pressed="true"] {
  background: #393568;
  color: #eceaff;
}
nav svg {
  flex-shrink: 0;
}
nav p,
.common {
  border-top: 1px solid #333b61;
  margin-top: 14px;
  padding: 22px 12px 10px;
}
.resume {
  padding: 16px 22px;
  background: linear-gradient(120deg, #302c65, #212950);
  border: 1px solid #4a4989;
  border-radius: 15px;
  margin-bottom: 22px;
}
.resume b {
  margin-left: 10px;
}
.resume button,
header select {
  margin-left: auto;
}
.tools label,
.tools select,
.switch,
header select {
  background: #1d2444;
  border: 1px solid #384164;
  border-radius: 11px;
  color: #c3cae9;
  font-size: 14px;
}
.tools label {
  padding: 12px 16px;
  flex: 1;
  min-width: 200px;
}
.tools input {
  background: transparent;
  outline: none;
  min-width: 0;
  width: 100%;
}
.tools label:focus-within {
  border-color: #ac9cff;
}
kbd {
  border: 1px solid #495581;
  border-radius: 5px;
  padding: 0 7px;
}
.tools select {
  padding: 13px;
}
.switch {
  gap: 2px;
  padding: 4px;
}
.switch button {
  padding: 9px 12px;
  border-radius: 7px;
}
.switch button[aria-pressed="true"] {
  background: #5348ce;
  color: white;
}
header {
  margin: 28px 0 18px;
}
header h2 {
  font: 600 26px/1.25 var(--font-display);
}
header span,
small {
  font-size: 14px;
  color: #abb5d6;
}
header select {
  padding: 6px 10px;
  background: transparent;
  border-color: transparent;
}
option {
  background: #1d2444;
  color: white;
}
.groups {
  flex-wrap: wrap;
  margin-bottom: 20px;
  gap: 6px;
}
.groups button {
  font-size: 14px;
  padding: 7px 13px;
  border-radius: 20px;
  color: #c7cde7;
}
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.topic {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: start;
  gap: 17px;
  padding: 24px;
  border-radius: 16px;
  background: #1d2444;
  border: 1px solid #343d62;
  text-align: left;
  min-width: 0;
}
.topic:enabled:hover {
  border-color: var(--tint);
  background: #222b50;
}
.tile {
  display: grid;
  place-items: center;
  background: color-mix(in srgb, var(--tint) 13%, transparent);
  color: var(--tint);
  width: 46px;
  height: 46px;
  border-radius: 14px;
  flex-shrink: 0;
}
.tile svg {
  width: 25px;
  height: 25px;
}
.copy {
  min-width: 0;
  width: 100%;
}
.copy strong {
  font-size: 19px;
  display: block;
  font-weight: 600;
}
small {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-top: 4px;
}
.meter {
  width: 100%;
  margin-top: auto;
}
progress {
  width: 100%;
  height: 5px;
  display: block;
  margin-top: 10px;
  accent-color: var(--tint);
  border: none;
  border-radius: 5px;
  overflow: hidden;
  background: #363f65;
}
progress::-webkit-progress-bar {
  background: #363f65;
}
progress::-webkit-progress-value {
  background: var(--tint);
}
.action {
  color: #c5bcff;
  margin-left: auto;
  font-weight: 500;
  font-size: 14px;
  gap: 6px;
}
.grid .action {
  position: absolute;
  right: 22px;
  top: 32px;
}
.topic:disabled .action {
  color: #acb3ce;
}
.topic:disabled {
  background: #191f39;
  border-style: dashed;
  color: #bfc7df;
}
.topic:disabled .tile {
  color: #abb5d6;
  background: #273052;
}
.list {
  display: grid;
  gap: 8px;
}
.list .topic {
  align-items: center;
  flex-direction: row;
  padding: 14px 20px;
}
.list .meter {
  width: 24%;
  margin: auto 0;
}
.list .copy {
  flex: 1;
}
.list .action {
  width: 120px;
  justify-content: end;
}
.scroll {
  overflow: auto;
  border: 1px solid #35416b;
  border-radius: 14px;
}
table {
  width: 100%;
  text-align: left;
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}
th,
td {
  padding: 16px;
  border-bottom: 1px solid #30395c;
}
th {
  background: #202849;
  color: #b8c1e0;
  font-weight: 500;
}
td:first-child button:enabled,
.empty button {
  color: #bcb4ff;
  font-weight: 600;
}
.empty {
  text-align: center;
  padding: 80px 0;
  line-height: 2;
}
@media (max-width: 1120px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .library {
    gap: 20px;
    grid-template-columns: 215px minmax(0, 1fr);
  }
}
@media (max-width: 900px) {
  .library {
    display: block;
  }
  nav {
    display: flex;
    overflow: auto;
    margin-bottom: 16px;
  }
  nav p {
    display: none;
  }
  nav button {
    white-space: nowrap;
  }
  .common {
    margin: 0;
    border: 0;
  }
  .tools {
    flex-wrap: wrap;
  }
}
@media (max-width: 600px) {
  .grid {
    grid-template-columns: 1fr;
  }
  .list .meter,
  header span,
  .list .tile {
    display: none;
  }
  .list .action {
    width: auto;
  }
  .tools label {
    flex-basis: 100%;
  }
  .resume {
    flex-wrap: wrap;
  }
}
</style>
