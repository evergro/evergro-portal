import { computed, ref, watch, type MaybeRefOrGetter, toValue } from "vue";
import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getScheduleOptions, getVisit, getVisits } from "@/services/api";
import type { ScheduleOptions, Visit, VisitStatus } from "@/types";

export const PAGE_LENGTH = 20;

export interface VisitFilters {
  status?: VisitStatus;
  service?: string;
  year?: string;
}

const method = (name: string) => `${config.apiPath}.${name}`;
// One flag, VITE_USE_MOCK_API, switches the whole app to the mocks
const mock = (fetcher: (params: Record<string, unknown>) => Promise<unknown>) =>
  config.useMockApi ? { resourceFetcher: ({ params }: { params: Record<string, unknown> }) => fetcher(params) } : {};

// The last visit the customer skipped or asked to move, so the list, the calendar and the visit all show it (spec 042)
export const changedVisit = ref<Visit | null>(null);

let options: ReturnType<typeof createResource<ScheduleOptions>> | undefined;

// No `cache` option on these: the browser cache is not keyed by customer, and a login can switch customers
export function useScheduleOptions() {
  options ??= createResource<ScheduleOptions>({
    url: method("get_schedule_options"),
    method: "GET",
    auto: true,
    ...mock(getScheduleOptions),
  });
  return options;
}

// The list: upcoming first, then the rest newest first, a page at a time. A filter change starts again at the top.
export function useVisitList(filters: MaybeRefOrGetter<VisitFilters>) {
  const visits = ref<Visit[]>([]);
  const hasMore = ref(false);
  const resource = createResource<Visit[]>({
    url: method("get_visits"),
    method: "GET",
    makeParams: (values?: { start?: number }) => ({
      ...withoutBlanks(toValue(filters)),
      start: values?.start ?? 0,
      page_length: PAGE_LENGTH,
    }),
    onSuccess(page: Visit[]) {
      const isFirstPage = !(resource.params as { start?: number } | null)?.start;
      visits.value = isFirstPage ? page : [...visits.value, ...page];
      hasMore.value = page.length === PAGE_LENGTH;
    },
    ...mock(getVisits),
  });
  watch(() => JSON.stringify(toValue(filters)), () => resource.fetch({ start: 0 }), { immediate: true });
  watch(changedVisit, (changed) => {
    if (changed) visits.value = visits.value.map((visit) => (visit.id === changed.id ? changed : visit));
  });
  return {
    resource,
    visits,
    hasMore,
    loadMore: () => resource.fetch({ start: visits.value.length }),
  };
}

// The visits of one month (YYYY-MM), for the calendar
export function useMonthVisits(month: MaybeRefOrGetter<string>) {
  const resource = createResource<Visit[]>({
    url: method("get_visits"),
    method: "GET",
    makeParams: () => ({ month: toValue(month) }),
    ...mock(getVisits),
  });
  watch(() => toValue(month), () => resource.fetch(), { immediate: true });
  watch(changedVisit, () => resource.fetch());
  return resource;
}

export function useVisit(visitId: MaybeRefOrGetter<string | null | undefined>) {
  const resource = createResource<Visit>({
    url: method("get_visit"),
    method: "GET",
    makeParams: () => ({ visit_id: toValue(visitId) }),
    ...mock((params) => getVisit(String(params.visit_id))),
  });
  const id = computed(() => toValue(visitId));
  watch(id, (value) => (value ? resource.fetch() : resource.reset()), { immediate: true });
  watch(changedVisit, (changed) => {
    if (changed && changed.id === id.value) resource.setData(changed);
  });
  return resource;
}

// Skip a visit, or ask to move it. Both return the visit as it is now, which every view then shows.
function useVisitChange(name: "skip_visit" | "request_reschedule") {
  return createResource<Visit>({
    url: method(name),
    method: "POST",
    onSuccess(visit: Visit) {
      changedVisit.value = visit;
    },
  });
}

export const useSkipVisit = () => useVisitChange("skip_visit");
export const useRequestReschedule = () => useVisitChange("request_reschedule");

function withoutBlanks(filters: VisitFilters) {
  return Object.fromEntries(Object.entries(filters).filter(([, value]) => value));
}
