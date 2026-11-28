<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import AsyncState from "@/components/AsyncState.vue";
import { useMonthVisits, useScheduleOptions, useVisitList, type VisitFilters } from "@/data/useVisits";
import type { VisitStatus } from "@/types";
import { clampMonth, getMonthOf, getToday, isMonth } from "./calendarGrid";
import { useWideScreen } from "./layout";
import ScheduleCalendar from "./ScheduleCalendar.vue";
import VisitDetail from "./VisitDetail.vue";
import VisitFiltersBar from "./VisitFilters.vue";
import VisitList from "./VisitList.vue";

// One page for both sizes. A toggle picks the list (with its filters) or the calendar. From `lg` that is the left
// column and the visit is the right one, each scrolling on its own. Below `lg` a visit opens full screen.
const route = useRoute();
const router = useRouter();
const options = useScheduleOptions();
const routeVisitId = computed(() => (route.params.id ? String(route.params.id) : null));
// A desktop with no visit in the URL shows the next upcoming one, else the latest
const detailId = computed(() => routeVisitId.value ?? options.data?.defaultVisitId ?? null);
// A phone has nothing open until a visit is in the URL, so nothing looks picked
const isWide = useWideScreen();
const pickedId = computed(() => (isWide.value ? detailId.value : routeVisitId.value));

// The view, month and filters live in the URL, so a refresh or a shared link keeps them
const queryText = (key: string) => (typeof route.query[key] === "string" ? (route.query[key] as string) : undefined);
const setQuery = (values: Record<string, string | undefined>) => router.replace({ query: { ...route.query, ...values } });
const view = computed(() => (queryText("view") === "calendar" ? "calendar" : "list"));

const filters = computed<VisitFilters>(() => ({
  status: queryText("status") as VisitStatus | undefined,
  service: queryText("service"),
  year: queryText("year"),
}));
const list = useVisitList(filters);
// The list keeps every page it loaded, so the empty state looks at that, not at the last page
const listState = computed(() => ({
  data: list.visits.value,
  loading: list.resource.loading,
  error: list.resource.error,
  reload: () => list.resource.fetch({ start: 0 }),
}));

const month = computed(() => {
  const asked = queryText("month");
  const wanted = isMonth(asked) ? asked : getMonthOf(getToday());
  return options.data ? clampMonth(wanted, options.data.firstMonth, options.data.lastMonth) : wanted;
});
const monthVisits = useMonthVisits(month);
// On a phone this opens the visit full screen, on a desktop it loads beside the list
const openVisit = (visitId: string) => router.push({ path: `/portal/schedule/${visitId}`, query: route.query });
</script>

<template>
  <!-- 10rem is the header (5rem) and the page's top and bottom padding (2.5rem each), so neither column scrolls the page -->
  <div class="mx-auto w-full max-w-4xl px-4 pt-6 md:px-8 md:pt-10 lg:grid lg:h-[calc(100dvh-10rem)] lg:max-w-6xl lg:grid-cols-[minmax(0,26rem)_minmax(0,1fr)] lg:gap-8">
    <div class="lg:-mr-3 lg:overflow-y-auto lg:overscroll-contain lg:pr-3" :class="{ 'hidden lg:block': routeVisitId }" data-testid="schedule-browse">
      <div class="mb-6">
        <p class="text-sm font-bold text-primary/50">Your garden, on track</p>
        <h1 class="mt-1 text-3xl font-black tracking-tight text-primary md:text-4xl">Schedule</h1>
      </div>

      <div class="mb-6 grid grid-cols-2 rounded-2xl bg-primary-soft p-1" role="tablist" aria-label="Schedule view">
        <button
          v-for="option in ['list', 'calendar'] as const"
          :key="option"
          type="button"
          role="tab"
          :aria-selected="view === option"
          class="min-h-11 rounded-xl text-sm font-bold capitalize transition-colors"
          :class="view === option ? 'bg-white text-primary shadow-sm' : 'text-primary/50 hover:text-primary'"
          @click="setQuery({ view: option === 'list' ? undefined : option })"
        >
          {{ option }}
        </button>
      </div>

      <div v-if="options.data && view === 'calendar'" class="mb-8">
        <ScheduleCalendar
          :month="month"
          :first-month="options.data.firstMonth"
          :last-month="options.data.lastMonth"
          :visits="monthVisits.data ?? []"
          :selected-id="pickedId"
          @update:month="setQuery({ month: $event })"
          @select="openVisit"
        />
      </div>

      <!-- v-show, so the pages already loaded stay when the calendar is shown -->
      <div v-show="view === 'list'">
        <VisitFiltersBar :filters="filters" :options="options.data" @change="setQuery({ ...$event })" />
        <AsyncState :resource="listState" empty-text="No visits match.">
          <VisitList
            :visits="list.visits.value"
            :selected-id="pickedId"
            :has-more="list.hasMore.value"
            :loading="list.resource.loading"
            @load-more="list.loadMore"
          />
        </AsyncState>
      </div>
    </div>
    <section class="lg:-mr-3 lg:overflow-y-auto lg:overscroll-contain lg:pr-3 lg:pb-6" :class="{ 'hidden lg:block': !routeVisitId }" aria-label="Visit details" data-testid="visit-panel">
      <VisitDetail :visit-id="detailId" />
    </section>
  </div>
</template>
