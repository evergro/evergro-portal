<script setup lang="ts">
import { computed } from "vue";
import StepSpinner from "./StepSpinner.vue";
import { FREQUENCY_CHOICES } from "../plan";

// Weekly or Biweekly (spec 060): one switch above the packages. A choice prices the page again on the server, so every
// amount below follows it. The thumb slides under the choice; with reduced motion it jumps.
const props = defineProps<{ modelValue: string; isBusy: boolean }>();
const emit = defineEmits<{ "update:modelValue": [value: "Weekly" | "Fortnightly"] }>();
const index = computed(() => Math.max(0, FREQUENCY_CHOICES.findIndex((choice) => choice.value === props.modelValue)));
</script>

<template>
  <div class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between" data-testid="offer-frequency">
    <p id="plan-frequency-label" class="flex items-center gap-2 text-sm font-extrabold text-primary">How often should we come?<StepSpinner v-if="isBusy" /></p>
    <div class="relative grid grid-cols-2 rounded-2xl bg-primary-soft p-1 sm:w-80" role="radiogroup" aria-labelledby="plan-frequency-label">
      <span class="pointer-events-none absolute inset-y-1 left-1 w-[calc(50%-0.25rem)] rounded-xl bg-white shadow-sm transition-transform duration-200 ease-out motion-reduce:transition-none" :style="{ transform: `translateX(${index * 100}%)` }" aria-hidden="true" />
      <button v-for="choice in FREQUENCY_CHOICES" :key="choice.value" type="button" role="radio" :aria-checked="modelValue === choice.value" :disabled="isBusy" :data-testid="`offer-frequency-${choice.value}`" class="relative min-h-12 rounded-xl px-3 py-1.5 text-center leading-tight transition-colors disabled:cursor-wait" :class="modelValue === choice.value ? 'text-primary' : 'text-primary/60 hover:text-primary'" @click="emit('update:modelValue', choice.value)">
        <span class="block text-sm font-black">{{ choice.label }}</span>
        <span class="block text-xs font-semibold opacity-70">{{ choice.hint }}</span>
      </button>
    </div>
  </div>
</template>
