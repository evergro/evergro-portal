<script setup lang="ts">
import { computed } from "vue";
import PlanFrequencySwitch from "@/features/promo/components/PlanFrequencySwitch.vue";
import PlanPills from "@/features/promo/components/PlanPills.vue";
import type { QuoteChoice } from "@/types";
import { getChoiceId } from "./quoteTotals";

// The quote's plans as the offer page shows them: Essential, Standard and Premium, and Weekly or Biweekly (spec 061).
// Every price is on the quote already, so a switch only picks the option; the server decides again when it is accepted.
const props = defineProps<{ choices: QuoteChoice[] }>();
const picked = defineModel<string>({ required: true });

const current = computed(() => props.choices.find((choice) => choice.id === picked.value) ?? props.choices[0]);
const frequency = computed(() => current.value.frequency);
const pills = computed(() => props.choices.filter((choice) => choice.frequency === frequency.value).map((choice) => ({ id: choice.packageId, label: choice.label, perMonth: choice.perMonth })));
const recommended = computed(() => props.choices.find((choice) => choice.isRecommended));
const pick = (packageId: string, next: string) => (picked.value = getChoiceId(props.choices, packageId, next) ?? getChoiceId(props.choices, current.value.packageId, next) ?? picked.value);
</script>

<template>
  <section class="card-shadow space-y-4 rounded-3xl border border-primary/10 bg-white p-4 md:p-5" data-testid="quote-plan-picker">
    <PlanFrequencySwitch :model-value="frequency" :is-busy="false" @update:model-value="pick(current.packageId, $event)" />
    <PlanPills :packages="pills" :model-value="current.packageId" :recommended-id="recommended?.frequency === frequency ? recommended.packageId : null" @update:model-value="pick($event, frequency)" />
  </section>
</template>
