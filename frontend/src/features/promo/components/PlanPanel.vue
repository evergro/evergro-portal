<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import type { OfferPackage } from "@/types";
import { getMeasuredText, type PlanGroups } from "../plan";

// The chosen package in full (spec 060): its name and monthly price, what it adds to the package below, and everything
// it keeps from it. The recommended one says why. The panel is the tabpanel of the pills above it.
defineProps<{ item: OfferPackage; groups: PlanGroups; isRecommended: boolean; reasons: string[]; isBusy: boolean }>();
</script>

<template>
  <div id="plan-panel" role="tabpanel" :aria-labelledby="`plan-tab-${item.id}`" :aria-busy="isBusy" tabindex="0" class="card-shadow overflow-hidden rounded-3xl border border-primary/10 bg-white outline-none focus-visible:ring-2 focus-visible:ring-primary" data-testid="offer-plan-panel">
    <Transition name="plan-panel" mode="out-in">
      <div :key="item.id" :class="isBusy && 'opacity-60'" class="transition-opacity">
        <div class="bg-primary-soft p-5 md:flex md:items-end md:justify-between md:gap-6 md:p-6">
          <div class="min-w-0">
            <span v-if="isRecommended" class="mb-2 inline-flex items-center gap-1.5 rounded-full bg-accent px-3 py-1 text-xs font-extrabold text-primary"><AppIcon name="spark" :size="13" />Recommended for you</span>
            <h2 class="text-xl leading-tight font-black text-balance text-primary md:text-2xl" data-testid="offer-panel-name">{{ item.name }}</h2>
            <p class="mt-1 text-xs font-semibold text-primary/65" data-testid="offer-package-measured">{{ getMeasuredText(item) }}</p>
          </div>
          <p v-if="item.perMonth != null" class="mt-3 flex items-baseline gap-1.5 md:mt-0 md:shrink-0" data-testid="offer-panel-price">
            <span class="text-4xl leading-none font-black tracking-tight text-primary"><MovingAmount :amount="item.perMonth" /></span>
            <span class="text-sm font-bold text-primary/60">a month</span>
          </p>
          <p v-else class="mt-3 text-base font-black text-primary md:mt-0">We quote this one</p>
        </div>

        <div class="space-y-5 p-5 md:p-6" data-testid="offer-package-features">
          <section v-if="groups.added.length" data-testid="offer-package-added">
            <h3 class="text-sm font-black text-primary">Added in {{ item.label }}</h3>
            <ul class="mt-2 space-y-2">
              <li v-for="line in groups.added" :key="line" class="flex items-start gap-2.5 rounded-2xl bg-accent-soft px-3 py-2.5 text-sm font-bold text-primary"><AppIcon name="plus" :size="15" class="mt-0.5 shrink-0" />{{ line }}</li>
            </ul>
          </section>
          <section data-testid="offer-package-kept">
            <h3 class="text-sm font-black text-primary">{{ groups.basedOn ? `Everything in ${groups.basedOn}` : "What we do" }}</h3>
            <ul class="mt-2 space-y-2">
              <li v-for="line in groups.kept" :key="line" class="flex items-start gap-2.5 text-sm text-stone-600"><AppIcon name="check" :size="15" class="mt-0.5 shrink-0 text-primary" />{{ line }}</li>
            </ul>
          </section>
          <section v-if="isRecommended && reasons.length" class="rounded-2xl bg-accent-soft p-3 text-primary" data-testid="offer-reasons">
            <p class="flex items-center gap-2 text-sm font-black"><AppIcon name="spark" :size="14" />Why we recommend it</p>
            <p v-for="reason in reasons" :key="reason" class="mt-1.5 flex gap-2 text-sm leading-5"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0" />{{ reason }}</p>
          </section>
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
@media (prefers-reduced-motion: no-preference) {
  .plan-panel-enter-active,
  .plan-panel-leave-active {
    transition: opacity 0.14s ease, transform 0.14s ease;
  }
  .plan-panel-enter-from {
    opacity: 0;
    transform: translateY(6px);
  }
  .plan-panel-leave-to {
    opacity: 0;
  }
}
</style>
