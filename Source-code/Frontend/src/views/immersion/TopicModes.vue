<script setup lang="ts">
import type { Topic } from "@/lib/api/lessons";
defineProps<{ topic: Topic; continuing: boolean }>();
defineEmits<{ choose: [mode: "vocabulary" | "review" | "sentences"] }>();
</script>

<template>
  <section class="modes" aria-label="Choose how to learn">
    <h2 class="eyebrow">Choose how to learn</h2>
    <div class="choices">
      <article>
        <h3>Vocabulary</h3>
        <p v-if="!topic.total">No words have been added yet.</p>
        <p v-else>{{ topic.total - topic.remaining }} of {{ topic.total }} studied · {{ topic.due }} due</p>
        <button class="primary" :disabled="!topic.remaining" @click="$emit('choose', 'vocabulary')">
          {{ !topic.total ? "Vocabulary unavailable" : !topic.remaining ? "All words studied" :
            continuing ? "Resume vocabulary" : "Study vocabulary" }}
        </button>
        <button v-if="topic.due" class="secondary" @click="$emit('choose', 'review')">Review due words</button>
      </article>
      <article>
        <h3>Sentence learning</h3>
        <p v-if="!topic.sentence_count">No sentences are available for this topic yet.</p>
        <p v-else-if="topic.sentence_eligible === 0">Study or review a required word to unlock sentences.<span v-if="topic.sentence_examples?.length"> Try {{ topic.sentence_examples.join(" · ") }}.</span></p>
        <p v-else>{{ topic.sentence_eligible ?? topic.sentence_count }} of {{ topic.sentence_count }} sentences unlocked</p>
        <button class="primary" :disabled="!topic.sentence_count" @click="$emit('choose', 'sentences')">
          {{ topic.sentence_eligible === 0 && topic.sentence_count ? "View unlock options" : "Jumbler & Cloze" }}
        </button>
      </article>
    </div>
  </section>
</template>

<style scoped>
.modes { width: min(100%, 860px); margin: 0 auto; }
h2 { margin-bottom: 1rem; }
.choices { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
article { display: flex; flex-direction: column; gap: .8rem; background: #1d2444; border: 1px solid #414c74; border-radius: 20px; padding: clamp(1rem, 2vw, 1.5rem); }
h3 { font-size: 1.3rem; font-weight: 600; }
article p { color: #cad0e5; flex: 1; overflow-wrap: anywhere; }
article button:disabled { color: #cad0e5; background: #374160; }
@media (min-width: 720px) {
  .choices { align-items: start; }
}
</style>
