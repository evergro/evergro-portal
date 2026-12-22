<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { formatRand, useChangeOptions, useChangePlan, useChangePreview } from "@/data/usePlan";
import type { ChangeChoice } from "@/types";
import PlanChoice from "./PlanChoice.vue";
import PlanSummary from "./PlanSummary.vue";
import { frequencyText, groupByFrequency, packageTitle } from "./planText";

const { plan, propertyId } = defineProps<{ plan: string; propertyId: string }>();
const options = useChangeOptions(plan);
const preview = useChangePreview();
const change = useChangePlan();
const isDone = ref(false);
const groups = computed(() => groupByFrequency(options.data?.choices ?? []));
const error = computed(() => (change.error as { messages?: string[] } | null)?.messages?.[0] ?? (change.error ? "We could not change the plan. Please try again." : ""));

async function choose(choice: ChangeChoice) {
  await preview.submit({ subscription: plan, package: choice.package, frequency: choice.frequency });
}

async function confirm() {
  await change.submit({ subscription: plan, package: preview.data?.package, frequency: preview.data?.frequency });
  isDone.value = true;
}
</script>

<template>
  <ThumbPage max-width="max-w-3xl" align-top>
    <AsyncState :resource="options">
      <AppCard v-if="isDone" data-testid="change-done">
        <p class="text-xl font-extrabold text-primary">Your plan will change</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">The new plan starts on {{ preview.data?.effectiveOnText }}. Until then nothing changes. We have sent you a message.</p>
        <router-link :to="`/portal/account/properties/${propertyId}`" class="mt-5 block"><AppButton>Back to my property</AppButton></router-link>
      </AppCard>
      <div v-else-if="preview.data" class="space-y-4" data-testid="change-confirm">
        <div class="grid grid-cols-2 gap-3">
          <AppCard class="!p-4">
            <p class="text-xs font-bold uppercase text-stone-500">Now</p>
            <p class="mt-1 text-2xl font-extrabold text-stone-700">{{ formatRand(preview.data.perMonthNow) }}</p>
            <p class="text-sm text-stone-600">a month</p>
          </AppCard>
          <AppCard class="!border-primary !bg-primary-soft !p-4">
            <p class="text-xs font-bold uppercase text-primary">New</p>
            <p class="mt-1 text-2xl font-extrabold text-primary">{{ formatRand(preview.data.perMonthAfter) }}</p>
            <p class="text-sm text-stone-600">a month</p>
          </AppCard>
        </div>
        <PlanSummary
          title="Your new plan"
          :rows="[
            `${preview.data.visitsPerMonth} visits a month. ${frequencyText(preview.data.frequency)}.`,
            `It starts on ${preview.data.effectiveOnText}, with your next bill.`,
            'Until then nothing changes.',
          ]"
        />
        <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
        <AppButton :disabled="change.loading" @click="confirm">Confirm the change</AppButton>
        <AppButton variant="secondary" @click="preview.reset()">Choose again</AppButton>
      </div>
      <div v-else class="space-y-6">
        <p class="text-sm leading-6 text-stone-600">Pick the plan for {{ options.data?.property }}. It starts on {{ options.data?.effectiveOnText }}, with your next bill.</p>
        <section v-for="group in groups" :key="group.frequency" :aria-label="group.title">
          <h2 class="mb-3 text-sm font-extrabold text-primary">{{ group.title }}</h2>
          <div class="grid gap-3 md:grid-cols-3">
            <PlanChoice
              v-for="choice in group.choices"
              :key="choice.package + choice.frequency"
              :title="packageTitle(choice)"
              :price="formatRand(choice.perMonth)"
              price-note="a month"
              :badge="choice.isCurrent ? 'Your plan now' : undefined"
              :is-current="choice.isCurrent"
              :disabled="choice.isCurrent"
              data-testid="change-choice"
              @click="choose(choice)"
            />
          </div>
        </section>
      </div>
    </AsyncState>
  </ThumbPage>
</template>
