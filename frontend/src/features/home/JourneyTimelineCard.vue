<script setup lang="ts">
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import type { HomeData } from "@/types";

// "What happens next" (spec 061): the five steps from asking to the first paid invoice. The server reads each step from
// the customer's records, so the marker moves by itself. The card goes away when the journey is done.
defineProps<{ timeline: HomeData["timeline"] }>();
</script>

<template>
  <AppCard v-if="timeline" data-testid="journey-timeline" class="mb-5">
    <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">What happens next</p>
    <ol class="mt-3">
      <li v-for="(step, index) in timeline" :key="step.id" :data-testid="`journey-${step.id}`" :data-state="step.state" class="flex gap-3">
        <div class="flex flex-col items-center">
          <span
            class="grid size-7 shrink-0 place-items-center rounded-full text-xs font-black"
            :class="{ 'bg-accent text-primary': step.state === 'done', 'bg-primary text-white ring-4 ring-accent/40': step.state === 'current', 'border-2 border-primary/20 text-primary/40': step.state === 'upcoming' }"
          >
            <AppIcon v-if="step.state === 'done'" name="check" :size="14" />
            <template v-else>{{ index + 1 }}</template>
          </span>
          <span v-if="index < timeline.length - 1" class="my-1 w-0.5 flex-1" :class="step.state === 'done' ? 'bg-accent' : 'bg-primary/15'" />
        </div>
        <div class="min-w-0 pb-4">
          <p class="font-extrabold" :class="step.state === 'upcoming' ? 'text-primary/55' : 'text-primary'">{{ step.label }}</p>
          <p class="text-sm leading-6" :class="step.state === 'current' ? 'text-primary/80' : 'text-primary/55'">{{ step.detail }}</p>
          <router-link v-if="step.link && step.state === 'current'" :to="step.link" class="inline-flex min-h-11 items-center gap-1.5 text-sm font-bold text-primary" :data-testid="`journey-${step.id}-link`">Open<AppIcon name="arrow" :size="16" /></router-link>
        </div>
      </li>
    </ol>
  </AppCard>
</template>
