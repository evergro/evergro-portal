<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import type { OfferPackage } from "@/types";
import { getMeasuredText, type PlanFeatures } from "../plan";

// One package as a block: its price on the left and what it does on the right; on a phone the price is a band across the
// top, so the list has the full width (spec 052). The recommended one has a green
// price side and a badge; the chosen one a green edge. On a phone only the recommended block lists its work.
defineProps<{ item: OfferPackage; features: PlanFeatures; isRecommended: boolean; isChosen: boolean; reasons: string[] }>();
</script>

<template>
  <button
    type="button"
    role="radio"
    :aria-checked="isChosen"
    :data-testid="`offer-package-${item.id}`"
    :data-recommended="isRecommended || undefined"
    class="card-shadow block w-full overflow-hidden rounded-3xl border bg-white text-left transition active:scale-[0.99] motion-reduce:active:scale-100"
    :class="isChosen ? 'border-primary ring-2 ring-primary' : 'border-primary/10 hover:border-primary/35'"
  >
    <!-- The grid is inside the button: Safari does not lay a grid out on the button itself -->
    <span class="block md:grid md:grid-cols-[11rem_minmax(0,1fr)]">
      <span class="flex items-center justify-between gap-3 px-4 py-3 md:flex-col md:items-stretch md:justify-start md:gap-4 md:p-5" :class="isRecommended ? 'bg-primary text-white' : 'bg-primary-soft text-primary'">
        <span v-if="item.perMonth != null" class="flex items-baseline gap-1.5 md:block" data-testid="offer-package-price">
          <span class="block text-2xl leading-tight font-black tracking-tight md:text-3xl"><MovingAmount :amount="item.perMonth" :on-dark="isRecommended" /></span>
          <span class="block text-xs font-bold opacity-70">/month</span>
        </span>
        <span v-else class="block text-base leading-tight font-black">We quote this one</span>
        <span class="grid size-7 shrink-0 place-items-center rounded-full border-2" :class="isChosen ? (isRecommended ? 'border-accent bg-accent text-primary' : 'border-primary bg-primary text-white') : isRecommended ? 'border-white/40' : 'border-primary/25'" aria-hidden="true"><AppIcon v-if="isChosen" name="check" :size="15" /></span>
      </span>
      <span class="block min-w-0 p-4 md:p-5">
        <span v-if="isRecommended" class="mb-2 inline-block rounded-full bg-accent px-3 py-1 text-xs font-extrabold text-primary" data-testid="offer-recommended-badge">Recommended for you</span>
        <span class="block text-lg font-black text-primary md:text-xl">{{ item.name }}</span>
        <span class="mt-1 block text-xs font-semibold text-stone-500" data-testid="offer-package-measured">{{ getMeasuredText(item) }}</span>
        <span class="mt-3 space-y-2 border-t border-primary/10 pt-3" :class="isRecommended ? 'block' : 'hidden md:block'" data-testid="offer-package-features">
          <span v-if="features.basedOn" class="block text-sm font-black text-primary">Everything in {{ features.basedOn }}, plus:</span>
          <span v-for="line in features.items" :key="line" class="flex items-start gap-2 text-sm text-stone-600"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0 text-primary" />{{ line }}</span>
        </span>
        <span v-if="isRecommended && reasons.length" class="mt-4 block rounded-2xl bg-accent-soft p-3 text-primary" data-testid="offer-reasons">
          <span class="flex items-center gap-2 text-sm font-black"><AppIcon name="spark" :size="14" />Why we recommend it</span>
          <span v-for="reason in reasons" :key="reason" class="mt-1.5 flex gap-2 text-sm leading-5"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0" />{{ reason }}</span>
        </span>
      </span>
    </span>
  </button>
</template>
