<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import type { Visit } from "@/types";
import VisitCard from "./VisitCard.vue";

const props = defineProps<{ visits: Visit[]; selectedId?: string | null; hasMore: boolean; loading: boolean }>();
const emit = defineEmits<{ loadMore: [] }>();

// Past visits load by themselves when the end of the list scrolls into view
const end = ref<HTMLElement>();
const observer = new IntersectionObserver((entries) => {
  if (entries.some((entry) => entry.isIntersecting) && props.hasMore && !props.loading) emit("loadMore");
});
// Observing again after each page reports the end at once if it is still on screen, so a short page keeps loading
watch(
  [end, () => props.loading],
  ([element, loading]) => {
    observer.disconnect();
    if (element && !loading) observer.observe(element);
  },
  { immediate: true },
);
onBeforeUnmount(() => observer.disconnect());

// With two properties the rows are otherwise the same, so each names its street
const hasSeveralProperties = computed(() => new Set(props.visits.map((visit) => visit.property)).size > 1);

// Visits still to come under "Coming up", soonest first. The rest by month, newest first, as the API sends them.
const groups = computed(() => {
  const result: { label: string; visits: Visit[] }[] = [];
  for (const visit of props.visits) {
    const isPending = visit.isAhead || (visit.hold === "active" && !visit.progress);
    const label = isPending ? (visit.hold ? "On hold" : "Coming up") : visit.month;
    const last = result.at(-1);
    if (last?.label === label) last.visits.push(visit);
    else result.push({ label, visits: [visit] });
  }
  return result;
});
</script>

<template>
  <div class="space-y-8" data-testid="visit-list">
    <section v-for="group in groups" :key="group.label">
      <p class="mb-3 text-sm font-extrabold text-primary">{{ group.label }}</p>
      <div class="space-y-3">
        <VisitCard v-for="visit in group.visits" :key="visit.id" :visit="visit" :selected="visit.id === selectedId" :show-property="hasSeveralProperties" />
      </div>
    </section>
    <div v-if="hasMore" ref="end" class="py-4 text-center text-sm font-bold text-primary/50" role="status">
      {{ loading ? "Loading older visits…" : "" }}
    </div>
  </div>
</template>
