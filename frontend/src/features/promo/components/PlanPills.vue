<script setup lang="ts">
import { nextTick, ref } from "vue";
import MovingAmount from "@/components/MovingAmount.vue";
import type { OfferPackage } from "@/types";
import { getNextPillId } from "../plan";

// The quote page shows the same pills for the plans on a quote (spec 061)
type PillPackage = Pick<OfferPackage, "id" | "label" | "perMonth">;

// Essential, Standard and Premium as three pills (spec 060). The recommended one carries a badge. Each pill is a tab:
// the arrow keys move between them, and the panel below shows the chosen package in full.
const props = defineProps<{ packages: PillPackage[]; modelValue: string; recommendedId: string | null }>();
const emit = defineEmits<{ "update:modelValue": [id: string] }>();
const pills = ref<HTMLElement[]>([]);

async function move(event: KeyboardEvent) {
  const id = getNextPillId(props.packages.map((item) => item.id), props.modelValue, event.key);
  if (!id) return;
  event.preventDefault();
  emit("update:modelValue", id);
  await nextTick();
  pills.value.find((pill) => pill.dataset.id === id)?.focus();
}
</script>

<template>
  <div class="grid grid-cols-3 gap-2 pt-3 md:gap-3" role="tablist" aria-label="Packages" data-testid="offer-pills" @keydown="move">
    <button v-for="item in packages" :id="`plan-tab-${item.id}`" :key="item.id" ref="pills" type="button" role="tab" :aria-selected="modelValue === item.id" aria-controls="plan-panel" :tabindex="modelValue === item.id ? 0 : -1" :data-id="item.id" :data-testid="`offer-package-${item.id}`" :data-recommended="item.id === recommendedId || undefined" class="relative flex min-h-[4.5rem] min-w-0 flex-col items-center justify-center rounded-2xl border px-1.5 pt-3 pb-2.5 text-center transition active:scale-[0.98] motion-reduce:active:scale-100 md:min-h-24 md:px-4" :class="modelValue === item.id ? 'border-primary bg-primary text-white shadow-md' : 'border-primary/12 bg-white text-primary hover:border-primary/40'" @click="emit('update:modelValue', item.id)">
      <span v-if="item.id === recommendedId" class="absolute -top-2.5 left-1/2 -translate-x-1/2 rounded-full bg-accent px-2 py-0.5 text-[0.625rem] leading-4 font-extrabold whitespace-nowrap text-primary md:text-xs" data-testid="offer-recommended-badge">Recommended</span>
      <span class="block max-w-full truncate text-sm font-black md:text-lg">{{ item.label }}</span>
      <span v-if="item.perMonth != null" class="mt-0.5 block text-sm font-extrabold tracking-tight md:text-xl" data-testid="offer-package-price"><MovingAmount :amount="item.perMonth" :on-dark="modelValue === item.id" /></span>
      <span v-else class="mt-0.5 block text-xs font-bold">We quote</span>
      <span class="block text-[0.6875rem] font-semibold opacity-65 md:text-xs">a month</span>
    </button>
  </div>
</template>
