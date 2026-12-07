<script setup lang="ts">
import { computed } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import { formatRand } from "@/data/useOfferFlow";
import type { OfferAddOn, OfferDeal, OfferPackage } from "@/types";
import { getAddOnTotals, getFrequencyHint, isDealLost } from "../plan";

// The card beside the packages on a laptop, and the bar at the bottom of a phone (spec 052). The total and the button
// are one element, placed by CSS.
const props = defineProps<{ selected: OfferPackage | undefined; frequency: string; addOns: OfferAddOn[]; chosen: string[]; deals: OfferDeal[]; monthlyTotal: number | null; buttonLabel: string; isAcknowledged: boolean }>();
const emit = defineEmits<{ next: [] }>();
const totals = computed(() => getAddOnTotals(props.addOns, props.chosen));
const amountText = (addOn: OfferAddOn) => (addOn.perMonth != null ? `${formatRand(addOn.perMonth)} a month` : addOn.onceOff != null ? `${formatRand(addOn.onceOff)} once-off` : "We confirm the price");
</script>

<template>
  <aside class="md:sticky md:top-6" data-testid="offer-summary">
    <div class="card-shadow rounded-3xl bg-white p-6">
      <h2 class="text-lg font-black text-primary">Your plan</h2>
      <ul class="mt-4 space-y-2.5 text-sm">
        <li v-if="selected" class="flex justify-between gap-3"><span class="text-stone-600">{{ selected.name }}<span class="block text-xs text-stone-500">{{ getFrequencyHint(frequency) }}</span></span><span class="shrink-0 font-bold text-primary"><MovingAmount v-if="selected.perMonth != null" :amount="selected.perMonth" /><template v-else>We confirm the price</template></span></li>
        <li v-for="addOn in totals.chosen" :key="addOn.id" class="flex justify-between gap-3"><span class="text-stone-600">{{ addOn.name }}</span><span class="shrink-0 text-right font-bold tabular-nums text-primary">{{ amountText(addOn) }}</span></li>
      </ul>

      <ul v-if="deals.length" class="mt-4 space-y-2 border-t border-primary/8 pt-4 text-sm" data-testid="offer-deals">
        <li v-for="deal in deals" :key="deal.label">
          <p v-if="isDealLost(deal, addOns, chosen)" class="text-stone-500" data-testid="offer-deal-lost"><span class="block font-bold line-through decoration-2">{{ deal.label }}</span>Your first cut is not free because you chose a clean-up first.</p>
          <p v-else class="flex items-start gap-2 rounded-2xl bg-accent-soft p-3 font-extrabold text-primary"><AppIcon name="spark" :size="16" class="mt-0.5 shrink-0" />{{ deal.label }}</p>
        </li>
      </ul>

      <p class="mt-4 text-xs text-stone-500">Prices are in rand. No VAT is added.</p>

      <div class="max-md:safe-bottom max-md:fixed max-md:inset-x-0 max-md:bottom-0 max-md:z-30 max-md:flex max-md:items-center max-md:gap-4 max-md:border-t max-md:border-primary/10 max-md:bg-white/95 max-md:px-4 max-md:pt-3 max-md:backdrop-blur-xl md:mt-4 md:border-t md:border-primary/8 md:pt-4">
        <div class="min-w-0 flex-1" data-testid="offer-plan-total">
          <p class="flex flex-col md:flex-row md:items-end md:justify-between md:gap-3">
            <span class="text-xs font-bold text-primary/55 md:text-sm md:text-primary">Each month</span>
            <span v-if="monthlyTotal != null" class="text-2xl font-black tracking-tight text-primary md:text-3xl"><MovingAmount :amount="monthlyTotal" /></span>
            <span v-else class="text-base font-black text-primary">We confirm the price</span>
          </p>
          <p v-if="totals.onceOff" class="flex gap-1 text-xs font-bold text-primary/65 md:mt-1 md:justify-between md:text-sm" data-testid="offer-plan-once-off">
            <span class="max-md:hidden">Once-off on your first visit</span><MovingAmount :amount="totals.onceOff" /><span class="md:hidden">once-off</span>
          </p>
        </div>
        <div class="w-44 shrink-0 md:mt-4 md:w-full">
          <AppButton data-testid="offer-plan-next" @click="emit('next')">
            <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
            <template v-else>{{ buttonLabel }}<AppIcon name="arrow" :size="18" /></template>
          </AppButton>
        </div>
      </div>
    </div>
  </aside>
</template>
