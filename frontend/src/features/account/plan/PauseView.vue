<script setup lang="ts">
import ThumbPage from "@/components/ThumbPage.vue";
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import { formatRand, usePauseOptions, usePausePlan } from "@/data/usePlan";
import type { PauseChoice } from "@/types";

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
  <ThumbPage max-width="max-w-3xl">
    <AsyncState :resource="options">
      <AppCard v-if="isDone && chosen" data-testid="pause-done">
        <p class="text-xl font-extrabold text-primary">Your plan is paused</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">Visits stop on {{ chosen.startsOnText }} and start again on {{ chosen.resumesOnText }}. We have sent you a message to confirm it.</p>
        <router-link :to="`/portal/account/properties/${propertyId}`" class="mt-5 block"><AppButton>Back to my property</AppButton></router-link>
      </AppCard>
      <div v-else-if="chosen" class="space-y-4" data-testid="pause-confirm">
        <AppCard>
          <p class="text-xl font-extrabold text-primary">Pause for {{ chosen.months }} {{ chosen.months === 1 ? "month" : "months" }}</p>
          <ul class="mt-3 space-y-2 text-sm leading-6 text-stone-700">
            <li>Your last visit before the pause is the month you have already paid for.</li>
            <li>Visits stop on {{ chosen.startsOnText }}.</li>
            <li>Visits start again on {{ chosen.resumesOnText }}. We remind you a week before and ask you to confirm.</li>
            <li>You pay {{ formatRand(chosen.feePerMonth) }} a month while paused ({{ formatRand(chosen.fee) }} in all), taken from your card on your usual billing day.</li>
          </ul>
        </AppCard>
        <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
        <AppButton :disabled="pause.loading" @click="confirm">Confirm the pause</AppButton>
        <AppButton variant="secondary" @click="chosen = null">Choose again</AppButton>
      </div>
      <div v-else class="space-y-4">
        <p class="text-sm text-stone-600">Pause {{ options.data?.property }} for a short while. You can pause once a year.</p>
        <button
          v-for="choice in options.data?.choices"
          :key="choice.months"
          type="button"
          class="card-shadow block w-full rounded-3xl border border-primary/6 bg-white p-5 text-left disabled:opacity-50"
          :disabled="Boolean(choice.problem)"
          data-testid="pause-choice"
          @click="chosen = choice"
        >
          <span class="block font-extrabold text-primary">{{ choice.months }} {{ choice.months === 1 ? "month" : "months" }}</span>
          <span class="block text-sm text-stone-600">Back on {{ choice.resumesOnText }}. {{ formatRand(choice.fee) }} in fees.</span>
          <span v-if="choice.problem" class="mt-1 block text-sm font-semibold text-amber-800">{{ choice.problem }}</span>
        </button>
      </div>
    </AsyncState>
  </ThumbPage>
</template>
