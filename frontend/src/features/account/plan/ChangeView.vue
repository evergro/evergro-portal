<script setup lang="ts">
import ThumbPage from "@/components/ThumbPage.vue";
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import { formatRand, useChangeOptions, useChangePlan, useChangePreview } from "@/data/usePlan";
import type { ChangeChoice } from "@/types";

const { plan, propertyId } = defineProps<{ plan: string; propertyId: string }>();
const options = useChangeOptions(plan);
const preview = useChangePreview();
const change = useChangePlan();
const isDone = ref(false);
const frequencyText = (frequency: string) => (frequency === "Weekly" ? "Weekly" : "Every 2 weeks");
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
  <ThumbPage max-width="max-w-3xl">
    <AsyncState :resource="options">
      <AppCard v-if="isDone" data-testid="change-done">
        <p class="text-xl font-extrabold text-primary">Your plan will change</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">The new plan starts on {{ preview.data?.effectiveOnText }}. Until then nothing changes. We have sent you a message.</p>
        <router-link :to="`/portal/account/properties/${propertyId}`" class="mt-5 block"><AppButton>Back to my property</AppButton></router-link>
      </AppCard>
      <div v-else-if="preview.data" class="space-y-4" data-testid="change-confirm">
        <AppCard>
          <p class="text-xl font-extrabold text-primary">Your new plan</p>
          <ul class="mt-3 space-y-2 text-sm leading-6 text-stone-700">
            <li>{{ formatRand(preview.data.perMonthAfter) }} a month (now {{ formatRand(preview.data.perMonthNow) }}).</li>
            <li>{{ preview.data.visitsPerMonth }} visits a month, {{ frequencyText(preview.data.frequency).toLowerCase() }}.</li>
            <li>It starts on {{ preview.data.effectiveOnText }}, with your next bill.</li>
          </ul>
        </AppCard>
        <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
        <AppButton :disabled="change.loading" @click="confirm">Confirm the change</AppButton>
        <AppButton variant="secondary" @click="preview.reset()">Choose again</AppButton>
      </div>
      <div v-else class="space-y-4">
        <p class="text-sm text-stone-600">Pick the plan for {{ options.data?.property }}. It starts on {{ options.data?.effectiveOnText }}.</p>
        <button
          v-for="choice in options.data?.choices"
          :key="choice.package + choice.frequency"
          type="button"
          class="card-shadow block w-full rounded-3xl border bg-white p-5 text-left disabled:opacity-60"
          :class="choice.isCurrent ? 'border-primary' : 'border-primary/6'"
          :disabled="choice.isCurrent"
          data-testid="change-choice"
          @click="choose(choice)"
        >
          <span class="block font-extrabold text-primary">{{ choice.name }}, {{ frequencyText(choice.frequency).toLowerCase() }}</span>
          <span class="block text-sm text-stone-600">{{ formatRand(choice.perMonth) }} a month, {{ choice.visitsPerMonth }} visits a month</span>
          <span v-if="choice.isCurrent" class="mt-1 block text-sm font-semibold text-primary">Your plan now</span>
        </button>
      </div>
    </AsyncState>
  </ThumbPage>
</template>
