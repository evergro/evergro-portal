<script setup lang="ts">
import { computed } from "vue";
import { Select } from "frappe-ui";
import type { VisitFilters } from "@/data/useVisits";
import type { ScheduleOptions } from "@/types";
import { STATUSES } from "./visitStatus";

// Three frappe-ui Selects. An empty string is "All", which frappe-ui's Select keeps as a real value.
const props = defineProps<{ filters: VisitFilters; options?: ScheduleOptions | null }>();
const emit = defineEmits<{ change: [filters: VisitFilters] }>();

const statusOptions = [{ label: "All visits", value: "" }, ...STATUSES.map((status) => ({ label: status, value: status }))];
const serviceOptions = computed(() => [
  { label: "All services", value: "" },
  ...(props.options?.services ?? []).map((service) => ({ label: service.name, value: service.id })),
]);
const yearOptions = computed(() => {
  const first = Number(props.options?.firstMonth.slice(0, 4));
  const last = Number(props.options?.lastMonth.slice(0, 4));
  const years = first && last ? Array.from({ length: last - first + 1 }, (_, index) => String(last - index)) : [];
  return [{ label: "All years", value: "" }, ...years.map((year) => ({ label: year, value: year }))];
});

function update(key: keyof VisitFilters, value: unknown) {
  emit("change", { ...props.filters, [key]: value ? String(value) : undefined });
}
</script>

<template>
  <!-- Each filter is as wide as its words; on a narrow phone the last one goes to a second row -->
  <div class="flex flex-wrap gap-1.5 sm:gap-2" data-testid="visit-filters">
    <Select :model-value="filters.status ?? ''" :options="statusOptions" class="flex-auto" aria-label="Status" @update:model-value="update('status', $event)" />
    <Select :model-value="filters.service ?? ''" :options="serviceOptions" class="flex-auto" aria-label="Service" @update:model-value="update('service', $event)" />
    <Select :model-value="filters.year ?? ''" :options="yearOptions" class="flex-auto" aria-label="Year" @update:model-value="update('year', $event)" />
  </div>
</template>
