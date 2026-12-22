<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { formatRand, usePauseOptions, usePausePlan } from "@/data/usePlan";
import type { PauseChoice } from "@/types";
import PlanChoice from "./PlanChoice.vue";
import PlanSummary from "./PlanSummary.vue";
import { monthsText } from "./planText";

const { plan, propertyId } = defineProps<{ plan: string; propertyId: string }>();
const options = usePauseOptions(plan);
const pause = usePausePlan();
const chosen = ref<PauseChoice | null>(null);
const isDone = ref(false);
const error = computed(() => (pause.error as { messages?: string[] } | null)?.messages?.[0] ?? (pause.error ? "We could not pause the plan. Please try again." : ""));

async function confirm() {
  if (!chosen.value) return;
  await pause.submit({ subscription: plan, months: chosen.value.months });
  isDone.value = true;
}
</script>

<template>
  <ThumbPage max-width="max-w-3xl" align-top>
    <AsyncState :resource="options">
      <AppCard v-if="isDone && chosen" data-testid="pause-done">
        <p class="text-xl font-extrabold text-primary">Your plan is paused</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">Visits stop on {{ chosen.startsOnText }} and start again on {{ chosen.resumesOnText }}. We have sent you a message to confirm it.</p>
        <router-link :to="`/portal/account/properties/${propertyId}`" class="mt-5 block"><AppButton>Back to my property</AppButton></router-link>
      </AppCard>
      <div v-else-if="chosen" class="space-y-4" data-testid="pause-confirm">
        <PlanSummary
          :title="`Pause for ${monthsText(chosen.months)}`"
          :rows="[
            'Your last visit before the pause is in the month you have already paid for.',
            `Visits stop on ${chosen.startsOnText}.`,
            `Visits start again on ${chosen.resumesOnText}. We remind you a week before and ask you to confirm.`,
            `You pay ${formatRand(chosen.feePerMonth)} a month while paused (${formatRand(chosen.fee)} in all), taken from your card on your usual billing day.`,
          ]"
        />
        <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
        <AppButton :disabled="pause.loading" @click="confirm">Confirm the pause</AppButton>
        <AppButton variant="secondary" @click="chosen = null">Choose again</AppButton>
      </div>
      <div v-else class="space-y-4">
        <p class="text-sm leading-6 text-stone-600">Pause {{ options.data?.property }} for a short while. You can pause once a year.</p>
        <div class="grid gap-3 md:grid-cols-3">
          <PlanChoice
            v-for="choice in options.data?.choices"
            :key="choice.months"
            :title="monthsText(choice.months)"
            :price="formatRand(choice.fee)"
            price-note="in fees"
            :detail="`Back on ${choice.resumesOnText}`"
            :problem="choice.problem || undefined"
            :disabled="Boolean(choice.problem)"
            data-testid="pause-choice"
            @click="chosen = choice"
          />
        </div>
      </div>
    </AsyncState>
  </ThumbPage>
</template>
