<script setup lang="ts">
import { computed } from "vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import BeforeAfter from "@/components/BeforeAfter.vue";
import VisitHoldCard from "@/components/VisitHoldCard.vue";
import { useScheduleOptions, useVisit } from "@/data/useVisits";
import { getProgressText, getVisitLabel, getVisitTone } from "./visitStatus";
import VisitChangeCard from "./VisitChangeCard.vue";

// The whole visit. A desktop shows it beside the list, a phone shows it full screen.
const props = defineProps<{ visitId?: string | null }>();
const resource = useVisit(() => props.visitId);
const visit = computed(() => resource.data);
// Only after work that was done, and only when staff set the link on the Company
const options = useScheduleOptions();
const reviewUrl = computed(() => (visit.value?.status === "Completed" ? options.data?.reviewUrl : null));
// Someone else's visit and a missing one look the same: not found
const reasonTitle = computed(() => {
  if (visit.value?.request?.state === "Skipped by customer") return "You skipped this visit";
  return visit.value?.status === "Skipped" ? "Why we skipped" : "Why it moved";
});
// Tasks are filled from the plan before the visit (spec 056): planned until the visit is done, and of no use once it moved
const isDone = computed(() => visit.value?.status === "Completed");
const hasWork = computed(() => (isDone.value || (visit.value?.isAhead && !visit.value.hold)) && !!(visit.value?.tasks?.length || (isDone.value && visit.value?.summary)));
const isNotFound = computed(() => (resource.error as { exc_type?: string } | null)?.exc_type === "DoesNotExistError");

const minutes = (time?: string | null) => {
  const [hours, mins] = (time ?? "").split(":").map(Number);
  return hours * 60 + mins;
};
const onSite = computed(() => {
  if (!visit.value?.arrival || !visit.value.finish) return "";
  const total = minutes(visit.value.finish) - minutes(visit.value.arrival);
  return total >= 60 ? `${Math.floor(total / 60)}h ${total % 60}m` : `${total} min`;
});
</script>

<template>
  <p v-if="!visitId" class="py-10 text-center text-sm font-bold text-primary/50">Your visits will show here.</p>
  <p v-else-if="isNotFound" class="py-10 text-center text-sm font-bold text-primary/50">We couldn’t find that visit.</p>
  <AsyncState v-else :resource="resource" empty-text="We couldn’t find that visit.">
    <div v-if="visit" class="space-y-4" data-testid="visit-detail">
      <div class="rounded-3xl p-5" :class="getVisitTone(visit)">
        <p class="flex items-center gap-2 text-sm font-extrabold">
          <span class="grid size-6 place-items-center rounded-full bg-current/15"><AppIcon :name="visit.status === 'Completed' ? 'check' : 'clock'" :size="14" /></span>{{ getVisitLabel(visit) }}
        </p>
        <p class="mt-3 text-2xl font-black tracking-tight">{{ visit.date }}</p>
        <p class="mt-1 text-sm opacity-75">{{ visit.service }} · {{ visit.property }}</p>
        <p v-if="getProgressText(visit)" class="mt-3 text-sm font-bold" data-testid="visit-progress">{{ getProgressText(visit) }}</p>
      </div>

      <VisitHoldCard v-if="visit.hold" :hold="visit.hold" />

      <AppCard v-if="visit.arrival && visit.finish">
        <div class="grid grid-cols-3 divide-x divide-primary/8 text-center">
          <div><p class="text-xs text-primary/45">Arrived</p><p class="mt-1 font-black text-primary">{{ visit.arrival }}</p></div>
          <div><p class="text-xs text-primary/45">Finished</p><p class="mt-1 font-black text-primary">{{ visit.finish }}</p></div>
          <div><p class="text-xs text-primary/45">On site</p><p class="mt-1 font-black text-primary">{{ onSite }}</p></div>
        </div>
      </AppCard>
      <AppCard v-else-if="visit.timeWindow && !visit.hold && visit.progress !== 'confirming'">
        <p class="text-xs text-primary/45">Time window</p>
        <p class="mt-1 font-black text-primary">{{ visit.timeWindow }}</p>
      </AppCard>

      <VisitChangeCard :visit="visit" />

      <AppCard v-if="visit.reason" data-testid="visit-reason">
        <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">{{ reasonTitle }}</p>
        <p class="mt-2 text-sm leading-6 text-stone-700">{{ visit.reason }}</p>
        <router-link
          v-if="visit.newDate && visit.newVisitId"
          :to="{ path: `/portal/schedule/${visit.newVisitId}`, query: $route.query }"
          class="mt-4 flex min-h-12 items-center justify-between gap-3 rounded-2xl bg-accent-soft px-4 py-3 text-sm font-bold text-primary hover:bg-accent-soft/70"
          data-testid="new-visit-link"
        >
          <span>New date: {{ visit.newDate }}</span>
          <span class="flex items-center gap-1">See the new visit<AppIcon name="chevron" :size="16" /></span>
        </router-link>
      </AppCard>

      <div v-if="visit.beforePhoto && visit.afterPhoto">
        <p class="mb-2 px-1 text-sm font-extrabold text-primary">Before and after</p>
        <BeforeAfter :before="visit.beforePhoto" :after="visit.afterPhoto" />
      </div>

      <AppCard v-if="hasWork" data-testid="visit-tasks">
        <p class="text-sm font-extrabold text-primary">{{ isDone ? "What we did" : "What we’ll do" }}</p>
        <p v-if="visit.summary && isDone" class="mt-2 text-sm leading-6 text-stone-600">{{ visit.summary }}</p>
        <ul v-if="visit.tasks?.length" class="mt-3 space-y-3">
          <li v-for="task in visit.tasks" :key="task" class="flex items-center gap-3 text-sm text-stone-700">
            <span class="grid size-6 shrink-0 place-items-center rounded-full" :class="isDone ? 'bg-emerald-100 text-emerald-700' : 'bg-stone-100 text-stone-400'"><AppIcon name="check" :size="13" /></span>{{ task }}
          </li>
        </ul>
        <p v-if="visit.notes" class="mt-4 border-t border-primary/8 pt-4 text-sm leading-6 text-stone-500"><strong>Team note:</strong> {{ visit.notes }}</p>
      </AppCard>

      <AppCard v-if="visit.team" class="flex items-center gap-4">
        <span class="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-sm font-black text-white">{{ visit.team[0] }}</span>
        <div><p class="font-extrabold text-primary">{{ visit.team }}</p><p v-if="visit.teamNote" class="text-sm text-stone-500">{{ visit.teamNote }}</p></div>
      </AppCard>

      <AppCard v-if="reviewUrl" class="flex flex-col gap-4 sm:flex-row sm:items-center" data-testid="rate-us">
        <span class="grid size-12 shrink-0 place-items-center rounded-full bg-accent-soft text-primary"><AppIcon name="star" :size="22" /></span>
        <div class="min-w-0 flex-1">
          <p class="font-extrabold text-primary">How did we do?</p>
          <p class="text-sm text-stone-500">A quick Google review helps other households find us.</p>
        </div>
        <a :href="reviewUrl" target="_blank" rel="noopener noreferrer" class="flex min-h-11 shrink-0 items-center justify-center gap-2 rounded-2xl bg-primary px-5 text-sm font-bold text-white hover:bg-primary/90">Rate us on Google</a>
      </AppCard>
    </div>
  </AsyncState>
</template>
