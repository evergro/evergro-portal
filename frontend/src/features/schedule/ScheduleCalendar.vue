<script setup lang="ts">
import { computed } from "vue";
import { Select } from "frappe-ui";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import type { Visit } from "@/types";
import { addMonths, getMonthGrid, getMonthLabel, getMonthOf, getMonthsInYear, getToday, getYears } from "./calendarGrid";
import { STATUSES, getStatusDot, getVisitDot, getVisitLabel } from "./visitStatus";

const props = defineProps<{
  month: string;
  firstMonth: string;
  lastMonth: string;
  visits: Visit[];
  selectedId?: string | null;
}>();
const emit = defineEmits<{ "update:month": [month: string]; select: [visitId: string] }>();

const today = getToday();
const cells = computed(() => getMonthGrid(props.month));
const visitByDay = computed(() => new Map(props.visits.map((visit) => [visit.isoDate, visit])));
const hasHeld = computed(() => props.visits.some((visit) => visit.hold));
const hasConfirming = computed(() => props.visits.some((visit) => !visit.hold && visit.progress === "confirming"));
const hasArrived = computed(() => props.visits.some((visit) => !visit.hold && visit.progress === "arrived"));
const selectedDay = computed(() => props.visits.find((visit) => visit.id === props.selectedId)?.isoDate);
const year = computed(() => Number(props.month.slice(0, 4)));

const yearOptions = computed(() => getYears(props.firstMonth, props.lastMonth).map((value) => ({ label: String(value), value })));
const monthOptions = computed(() =>
  getMonthsInYear(year.value, props.firstMonth, props.lastMonth).map((value) => ({
    label: getMonthLabel(value).split(" ")[0],
    value,
  })),
);

function changeYear(value: unknown) {
  // Keep the same month in the new year when it is in range, otherwise its nearest month
  const months = getMonthsInYear(Number(value), props.firstMonth, props.lastMonth);
  const sameMonth = `${value}-${props.month.slice(5)}`;
  emit("update:month", months.includes(sameMonth) ? sameMonth : sameMonth < months[0] ? months[0] : months.at(-1)!);
}

function goToToday() {
  emit("update:month", getMonthOf(today));
  const visit = props.visits.find((item) => item.isoDate === today);
  if (visit && getMonthOf(today) === props.month) emit("select", visit.id);
}

// One state each: rest, hover (only a day with a visit), today (outline), selected (solid, never changed by hover)
function cellClass(iso: string) {
  const isSelected = iso === selectedDay.value;
  return [
    isSelected ? "bg-primary text-white" : visitByDay.value.has(iso) ? "text-stone-800 hover:bg-primary-soft" : "cursor-default text-stone-400",
    iso === today ? "today font-extrabold" : "",
  ];
}
</script>

<template>
  <AppCard data-testid="schedule-calendar">
    <div class="mb-3 flex items-center justify-between gap-3">
      <p class="text-lg font-extrabold text-primary" data-testid="calendar-month">{{ getMonthLabel(month) }}</p>
      <button type="button" class="min-h-9 shrink-0 rounded-xl border border-primary/15 px-3 text-xs font-bold text-primary hover:bg-primary-soft" @click="goToToday">Today</button>
    </div>
    <div class="mb-4 flex items-center gap-2">
      <button type="button" class="grid size-9 shrink-0 place-items-center rounded-xl text-primary hover:bg-primary-soft disabled:opacity-30 disabled:hover:bg-transparent" aria-label="Previous month" :disabled="month <= firstMonth" @click="emit('update:month', addMonths(month, -1))">
        <AppIcon name="chevron" :size="16" class="rotate-180" />
      </button>
      <Select :model-value="month" :options="monthOptions" class="min-w-0 flex-1" aria-label="Month" @update:model-value="emit('update:month', String($event))" />
      <Select :model-value="year" :options="yearOptions" class="w-24 shrink-0" aria-label="Year" @update:model-value="changeYear" />
      <button type="button" class="grid size-9 shrink-0 place-items-center rounded-xl text-primary hover:bg-primary-soft disabled:opacity-30 disabled:hover:bg-transparent" aria-label="Next month" :disabled="month >= lastMonth" @click="emit('update:month', addMonths(month, 1))">
        <AppIcon name="chevron" :size="16" />
      </button>
    </div>

    <div class="grid grid-cols-7 text-center text-xs font-bold text-stone-400">
      <span v-for="(day, index) in ['M', 'T', 'W', 'T', 'F', 'S', 'S']" :key="index" class="py-2">{{ day }}</span>
    </div>
    <div class="grid grid-cols-7 gap-1">
      <template v-for="(cell, index) in cells" :key="cell?.iso ?? `blank-${index}`">
        <span v-if="!cell" aria-hidden="true" />
        <button
          v-else-if="visitByDay.get(cell.iso)"
          type="button"
          class="relative grid h-11 place-items-center rounded-xl text-sm font-semibold transition-colors"
          :class="cellClass(cell.iso)"
          :aria-label="`${cell.day}: ${getVisitLabel(visitByDay.get(cell.iso)!)}`"
          :aria-pressed="cell.iso === selectedDay"
          :data-day="cell.iso"
          @click="emit('select', visitByDay.get(cell.iso)!.id)"
        >
          {{ cell.day }}
          <i class="absolute bottom-1 size-1.5 rounded-full" :class="[getVisitDot(visitByDay.get(cell.iso)!), cell.iso === selectedDay ? 'ring-2 ring-white' : '']" />
        </button>
        <span v-else class="grid h-11 place-items-center rounded-xl text-sm font-semibold" :class="cellClass(cell.iso)" :data-day="cell.iso" :aria-current="cell.iso === today ? 'date' : undefined">{{ cell.day }}</span>
      </template>
    </div>

    <div class="mt-5 flex flex-wrap gap-x-5 gap-y-2 border-t border-primary/8 pt-4 text-xs font-semibold text-stone-500" data-testid="calendar-legend">
      <span v-for="status in STATUSES" :key="status" class="flex items-center gap-2"><i class="size-2 rounded-full" :class="getStatusDot(status)" />{{ status }}</span>
      <span v-if="hasArrived" class="flex items-center gap-2"><i class="size-2 rounded-full bg-sky-500" />On site</span>
      <span v-if="hasConfirming" class="flex items-center gap-2"><i class="size-2 rounded-full bg-primary/40" />Being confirmed</span>
      <span v-if="hasHeld" class="flex items-center gap-2"><i class="size-2 rounded-full bg-amber-500" />On hold</span>
    </div>
  </AppCard>
</template>

<style scoped>
/* An inset line in the brand colour. Tailwind's ring colour comes from the frappe-ui preset, not the brand. */
.today {
  box-shadow: inset 0 0 0 1.5px var(--color-primary);
}
</style>
