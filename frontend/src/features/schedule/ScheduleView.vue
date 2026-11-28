<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import AsyncState from "@/components/AsyncState.vue";
import { useScheduleOptions, useVisitList, type VisitFilters } from "@/data/useVisits";
import type { VisitStatus } from "@/types";
import VisitDetail from "./VisitDetail.vue";
import VisitFiltersBar from "./VisitFilters.vue";
import VisitList from "./VisitList.vue";

// One page for both sizes. From `lg` the visit shows beside the list. Below it the list and the visit take turns.
const route = useRoute();
const router = useRouter();
const options = useScheduleOptions();
const routeVisitId = computed(() => (route.params.id ? String(route.params.id) : null));
// A desktop with no visit in the URL shows the next upcoming one, else the latest
const detailId = computed(() => routeVisitId.value ?? options.data?.defaultVisitId ?? null);
// Filters live in the URL, so a refresh or a shared link keeps them
const queryText = (key: string) => (typeof route.query[key] === "string" ? (route.query[key] as string) : undefined);
const filters = computed<VisitFilters>(() => ({
  status: queryText("status") as VisitStatus | undefined,
  service: queryText("service"),
  year: queryText("year"),
}));
const setFilters = (next: VisitFilters) => router.replace({ query: { ...route.query, ...next } });
const list = useVisitList(filters);
// The list keeps every page it loaded, so the empty state looks at that, not at the last page
const listState = computed(() => ({
  data: list.visits.value,
  loading: list.resource.loading,
  error: list.resource.error,
  reload: () => list.resource.fetch({ start: 0 }),
}));
</script>

<template>
  <div class="mx-auto w-full max-w-4xl px-4 pt-6 md:px-8 md:pt-10 lg:grid lg:max-w-6xl lg:grid-cols-[minmax(0,26rem)_minmax(0,1fr)] lg:items-start lg:gap-8">
    <div :class="{ 'hidden lg:block': routeVisitId }" data-testid="schedule-browse">
      <div class="mb-6">
        <p class="text-sm font-bold text-primary/50">Your garden, on track</p>
        <h1 class="mt-1 text-3xl font-black tracking-tight text-primary md:text-4xl">Schedule</h1>
      </div>
      <VisitFiltersBar :filters="filters" :options="options.data" @change="setFilters" />
      <AsyncState :resource="listState" empty-text="No visits match.">
        <VisitList
          :visits="list.visits.value"
          :selected-id="detailId"
          :has-more="list.hasMore.value"
          :loading="list.resource.loading"
          @load-more="list.loadMore"
        />
      </AsyncState>
    </div>
    <section
      class="lg:sticky lg:top-6"
      :class="{ 'hidden lg:block': !routeVisitId }"
      aria-label="Visit details"
    >
      <VisitDetail :visit-id="detailId" />
    </section>
  </div>
</template>
