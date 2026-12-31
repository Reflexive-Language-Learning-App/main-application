<script setup lang="ts">
import { languagePreference } from "@/lib/immersion/continuity";
import { computed, onMounted, ref } from "vue";
import { useAuthStore } from "@/store/auth";
import { catalogue, type Catalogue } from "@/lib/api/lessons";
import Icon from "@/components/StudyIcon.vue";
import "../learning.css";

const auth = useAuthStore();
const data = ref<Catalogue>();
const resume = computed(() =>
  data.value?.continuing.map((k) => data.value?.topics.find((t) => t.key === k && t.remaining)).find(Boolean),
);
const starters = computed(() => data.value?.topics.filter((t) => t.starter && (t.total || t.sentence_count)) ?? []);
onMounted(async () => {
  try {
    data.value = await catalogue(languagePreference());
  } catch {
    /* Account and Arena remain accessible. */
  }
});
</script>

<template>
  <div class="workspace dashboard">
    <header class="heading">
      <div>
        <p class="eyebrow">Home</p>
        <h1>Welcome{{ auth.email ? ", " + auth.email : "" }}</h1>
      </div>
      <RouterLink :to="{ name: 'settings' }" class="secondary"
        ><Icon name="sliders" />Manage account</RouterLink
      >
    </header>
    <div class="hero">
      <div>
        <p class="eyebrow">{{ data?.language?.toUpperCase() }} · Immersion</p>
        <h2>{{ resume ? resume.title : data?.ready ? "Learn by topic" : "Learn words" }}</h2>
        <p>
          {{
            resume
              ? "Pick up your practice from the last saved step."
              : !data?.ready ? "Browse available vocabulary and practise new words." : "Choose a topic and practise up to five words at a time."
          }}
        </p>
        <RouterLink class="primary" :to="{ path: '/app/study', query: { language: data?.language, topic: resume?.key } }"
          >{{ resume ? "Open topic" : "Start studying" }}<Icon name="arrow"
        /></RouterLink>
      </div>
      <svg viewBox="0 0 490 280" aria-hidden="true" class="art">
        <g fill="none" stroke="#a49aff" opacity=".24">
          <circle v-for="r in [104, 135, 166, 197, 228]" :key="r" cx="260" cy="140" :r="r" />
        </g>
        <g transform="translate(108 64) rotate(-14 90 78)">
          <rect width="160" height="166" rx="20" fill="#a5ebda" />
          <text x="80" y="103" text-anchor="middle" font-size="74" fill="#183a4e">á</text>
        </g>
        <g transform="translate(221 45) rotate(11 90 88)">
          <rect y="9" width="174" height="182" rx="22" fill="#7066dc" />
          <rect width="174" height="182" rx="22" fill="#ebe8ff" />
          <text x="87" y="120" text-anchor="middle" font-size="102" font-weight="600" fill="#4839bd">ñ</text>
          <path d="M63 151h48" stroke="#b7adff" stroke-width="6" stroke-linecap="round" />
        </g>
        <path
          fill="#ffcd81"
          d="M86 31l6 16 16 6-16 6-6 16-6-16-16-6 16-6zM401 182l6 22 22 6-22 6-6 22-6-22-22-6 22-6z"
        />
      </svg>
    </div>
    <div class="panels">
      <RouterLink to="/app/study?view=review">
        <Icon name="time" />
        <h3>Review</h3>
        <p>
          {{
            data?.due
              ? data.due + " words due for review"
              : data?.next_due
                ? "Next review · " + new Date(data.next_due).toLocaleString()
                : "Check which words are due for practice."
          }}
        </p>
        <b>Open review <Icon name="arrow" /></b>
      </RouterLink>
      <RouterLink to="/app/study">
        <Icon name="learn" />
        <h3>{{ data?.ready ? "Topic library" : "Vocabulary" }}</h3>
        <p v-if="data?.ready">
          {{ data.topics.filter((t) => t.total && t.path.length).length }} topics available ·
          {{ data.introduced }} words introduced
        </p>
        <p v-else>Check available study options.</p>
        <b>{{ data?.ready ? "Browse topics" : "Open Learn" }} <Icon name="arrow" /></b>
      </RouterLink>
      <RouterLink to="/app/arena">
        <Icon name="bolt" />
        <h3>Reflex Arena</h3>
        <p>Practise fast recall in a timed sprint.</p>
        <b>Open Arena <Icon name="arrow" /></b>
      </RouterLink>
    </div>
    <div v-if="starters.length" class="picks">
      <h3>Starter topics</h3>
      <RouterLink v-for="t in starters" :key="t.key" :to="{ path: '/app/study', query: { language: data?.language, topic: t.key } }"
        ><Icon :name="t.key" />{{ t.title }}</RouterLink
      >
    </div>
  </div>
</template>

<style scoped>
.hero {
  border: 1px solid #514c97;
  border-radius: 23px;
  padding: 48px;
  position: relative;
  overflow: hidden;
  background: linear-gradient(115deg, #282557, #36327b 65%, #5142b5);
}
.hero h2 {
  font: 600 46px/1.2 var(--font-display);
  margin: 12px 0;
}
.hero > div {
  position: relative;
  z-index: 1;
  max-width: 58%;
}
.hero p:not(.eyebrow) {
  color: #d3d4ec;
  font-size: 17px;
}
.hero a {
  margin-top: 30px;
}
.hero .primary {
  background: #ebeaff;
  color: #25205e;
}
.art {
  position: absolute;
  right: 1%;
  top: 0;
  width: 43%;
  height: 100%;
}
.panels {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 22px;
  margin: 24px 0 36px;
}
.panels a {
  padding: 28px;
  display: flex;
  flex-direction: column;
  align-items: start;
  gap: 10px;
  background: #1d2444;
  border: 1px solid #343e66;
  border-radius: 18px;
}
.panels a > svg {
  width: 30px;
  height: 30px;
  color: #76e0ce;
  margin-bottom: 8px;
}
.panels a:nth-child(2) > svg {
  color: #b2a9ff;
}
.panels a:last-child > svg {
  color: #ffca80;
}
h3 {
  font: 600 22px var(--font-display);
}
.panels p {
  font-size: 15px;
  color: var(--dim);
  margin-bottom: 20px;
}
.panels b,
.picks a {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 15px;
  font-weight: 550;
  color: #c1baff;
  margin-top: auto;
}
.picks {
  display: flex;
  flex-wrap: wrap;
  gap: 13px;
  align-items: center;
}
.picks h3 {
  margin-right: 12px;
}
.picks a {
  border: 1px solid #3a456d;
  color: #d2d9f6;
  border-radius: 12px;
  padding: 12px 18px;
}
@media (max-width: 800px) {
  .art {
    display: none;
  }
  .hero > div {
    max-width: 100%;
  }
  .hero {
    padding: 24px;
  }
  .panels {
    grid-template-columns: 1fr;
  }
}
</style>
