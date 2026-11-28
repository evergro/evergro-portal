<script setup lang="ts">
import { computed } from "vue";
import AppButton from "@/components/AppButton.vue";
import type { Visit } from "@/types";
import VisitCard from "./VisitCard.vue";

const props = defineProps<{ visits: Visit[]; selectedId?: string | null; hasMore: boolean; loading: boolean }>();
defineEmits<{ loadMore: [] }>();

// Upcoming visits under "Coming up", soonest first. The rest by month, newest first, as the API sends them.
const groups = computed(() => {
  const result: { label: string; visits: Visit[] }[] = [];
  for (const visit of props.visits) {
    const label = visit.status === "Upcoming" ? "Coming up" : visit.month;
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
        <VisitCard v-for="visit in group.visits" :key="visit.id" :visit="visit" :selected="visit.id === selectedId" />
      </div>
    </section>
    <AppButton v-if="hasMore" variant="secondary" class="w-full" :disabled="loading" @click="$emit('loadMore')">
      {{ loading ? "Loading…" : "Show more" }}
    </AppButton>
  </div>
</template>
