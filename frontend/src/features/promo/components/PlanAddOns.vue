<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";
import type { OfferAddOn } from "@/types";
import { getAddOnPriceText, isAddOnChoosable } from "../plan";

const props = defineProps<{ addOns: OfferAddOn[] }>();
const chosen = defineModel<string[]>({ required: true });
const toggle = (addOn: OfferAddOn) => {
  if (!isAddOnChoosable(addOn)) return;
  chosen.value = chosen.value.includes(addOn.id) ? chosen.value.filter((item) => item !== addOn.id) : [...chosen.value, addOn.id];
};
</script>

<template>
  <section v-if="props.addOns.length">
    <h2 class="text-xs font-extrabold tracking-[0.14em] text-primary/55 uppercase">Add-ons</h2>
    <div class="mt-3 grid gap-3 lg:grid-cols-2">
      <button v-for="addOn in props.addOns" :key="addOn.id" type="button" role="checkbox" :aria-checked="chosen.includes(addOn.id)" :aria-disabled="!isAddOnChoosable(addOn) || undefined" :data-testid="`offer-addon-${addOn.id}`" class="card-shadow flex min-h-16 items-start gap-3 rounded-3xl border bg-white px-4 py-3 text-left transition" :class="[chosen.includes(addOn.id) ? 'border-primary ring-1 ring-primary' : 'border-primary/10', !isAddOnChoosable(addOn) && 'cursor-default']" @click="toggle(addOn)">
        <span class="min-w-0 flex-1">
          <span class="block font-extrabold text-primary">{{ addOn.name }}</span>
          <span v-if="addOn.description" class="mt-0.5 block text-sm leading-5 text-stone-600" data-testid="offer-addon-about">{{ addOn.description }}</span>
          <span class="mt-1 block text-sm font-semibold text-primary/70" data-testid="offer-addon-price">{{ getAddOnPriceText(addOn) }}</span>
          <span v-if="addOn.isRequired" class="mt-0.5 block text-sm font-bold text-primary" data-testid="offer-addon-required">Needed first: your lawn has not been cut in a while</span>
        </span>
        <span v-if="addOn.isRequired" class="grid size-7 shrink-0 place-items-center rounded-full bg-primary text-accent" aria-hidden="true"><AppIcon name="lock" :size="14" /></span>
        <span v-else-if="isAddOnChoosable(addOn)" class="mt-0.5 grid size-7 shrink-0 place-items-center rounded-full border-2" :class="chosen.includes(addOn.id) ? 'border-primary bg-primary text-white' : 'border-primary/25'" aria-hidden="true"><AppIcon v-if="chosen.includes(addOn.id)" name="check" :size="14" /></span>
      </button>
    </div>
  </section>
</template>
