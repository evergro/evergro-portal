<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import BeforeAfter from "@/components/BeforeAfter.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import VisitHoldCard from "@/components/VisitHoldCard.vue";
import type { Visit } from "@/types";
import { isWideScreen } from "./layout";
import { getProgressText, getVisitLabel } from "./visitStatus";

// A phone expands the card into a preview. A desktop has no preview: the card opens the visit beside the list.
const props = defineProps<{ visit: Visit; selected?: boolean; showProperty?: boolean }>();
const open = ref(false);
const route = useRoute();
// Keeps the list's filters and calendar month in the URL when a visit is picked
const target = computed(() => ({ path: `/portal/schedule/${props.visit.id}`, query: route.query }));

function onClick(event: MouseEvent, navigate: (event: MouseEvent) => unknown) {
  if (isWideScreen()) return navigate(event);
  event.preventDefault();
  open.value = !open.value;
}
</script>

<template>
  <article
    class="overflow-hidden rounded-3xl border bg-white card-shadow transition"
    :class="selected ? 'border-primary/60 lg:bg-primary-soft/40' : 'border-primary/7'"
    :data-visit-id="visit.id"
  >
    <router-link v-slot="{ href, navigate }" :to="target" custom>
    <a
      :href="href"
      class="flex min-h-20 w-full items-center gap-3 p-4 text-left md:gap-4 hover:bg-primary-soft/40 md:p-5"
      :aria-expanded="open"
      :aria-current="selected ? 'true' : undefined"
      @click="onClick($event, navigate)"
    >
      <span class="grid size-12 shrink-0 place-items-center rounded-2xl bg-primary-soft text-center text-primary">
        <span class="text-lg font-black leading-none">{{ visit.day }}</span>
      </span>
      <span class="min-w-0 flex-1">
        <span class="block font-extrabold break-words text-primary">{{ visit.service }}</span>
        <span class="mt-1 block text-xs text-stone-500">{{ visit.date }}<template v-if="visit.timeWindow"> · {{ visit.timeWindow }}</template></span>
        <span v-if="showProperty" class="mt-0.5 block text-xs break-words text-stone-500" data-testid="visit-property">{{ visit.property }}</span>
        <span v-if="getProgressText(visit)" class="mt-1.5 block text-xs font-bold text-primary" data-testid="visit-progress">{{ getProgressText(visit) }}</span>
        <span v-if="visit.request?.state === 'Reschedule requested'" class="mt-1.5 inline-flex rounded-full bg-accent-soft px-2 py-0.5 text-xs font-bold whitespace-nowrap text-primary" data-testid="visit-move-asked">Move asked</span>
      </span>
      <!-- The sentence says it better than a badge, and needs the width on a phone -->
      <StatusBadge v-if="!getProgressText(visit)" :status="getVisitLabel(visit)" />
      <AppIcon name="chevron" :size="17" class="shrink-0 text-stone-400 transition" :class="{ 'rotate-90': open }" />
    </a>
    </router-link>
    <div v-if="open" class="border-t border-stone-100 p-4 md:p-5 lg:hidden" data-testid="visit-preview">
      <VisitHoldCard v-if="visit.hold" class="mb-4" :hold="visit.hold" />
      <p v-if="visit.reason" class="rounded-2xl bg-stone-50 p-4 text-sm leading-6 text-stone-700"><strong>Reason:</strong> {{ visit.reason }}</p>
      <p v-if="visit.newDate" class="mt-3 text-sm font-bold text-primary">
        New date:
        <router-link v-if="visit.newVisitId" :to="{ path: `/portal/schedule/${visit.newVisitId}`, query: route.query }" class="underline">{{ visit.newDate }}</router-link>
        <u v-else>{{ visit.newDate }}</u>
      </p>
      <div v-if="visit.arrival && visit.finish" class="mb-4 grid grid-cols-2 gap-3">
        <div class="rounded-2xl bg-primary-soft p-3"><p class="text-xs text-primary/50">Arrived</p><p class="mt-1 font-bold text-primary">{{ visit.arrival }}</p></div>
        <div class="rounded-2xl bg-primary-soft p-3"><p class="text-xs text-primary/50">Finished</p><p class="mt-1 font-bold text-primary">{{ visit.finish }}</p></div>
      </div>
      <BeforeAfter v-if="visit.beforePhoto && visit.afterPhoto" :before="visit.beforePhoto" :after="visit.afterPhoto" />
      <p v-if="visit.summary" class="mt-4 text-sm leading-6 text-stone-600">{{ visit.summary }}</p>
      <p v-if="visit.notes" class="mt-3 text-sm leading-6 text-stone-500"><strong>Team note:</strong> {{ visit.notes }}</p>
      <router-link :to="target" class="mt-4 flex min-h-12 items-center justify-center gap-2 rounded-2xl bg-primary-soft text-sm font-bold text-primary hover:bg-primary-soft/70">View more<AppIcon name="chevron" :size="16" /></router-link>
    </div>
  </article>
</template>
