<script setup lang="ts">
import ThumbPage from "@/components/ThumbPage.vue";
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { formatRand, useConfirmResume, usePlans } from "@/data/usePlan";

const plans = usePlans();
const confirm = useConfirmResume();
const toast = ref("");

async function confirmResume() {
  await confirm.submit({ subscription: plans.data?.find((plan) => plan.pause)?.id });
  await plans.reload();
  toast.value = "Thank you. Your restart date is confirmed.";
  window.setTimeout(() => (toast.value = ""), 2500);
}
</script>

<template>
  <ThumbPage max-width="max-w-3xl">
    <AsyncState :resource="plans" empty-text="You have no plan yet.">
      <div class="space-y-4">
        <AppCard v-for="plan in plans.data" :key="plan.id" data-testid="plan-card">
          <p class="text-lg font-extrabold text-primary">{{ plan.property }}</p>
          <p class="mt-1 text-sm text-stone-600">{{ formatRand(plan.perMonth) }} a month</p>
          <p v-if="plan.isEnding" class="mt-3 rounded-2xl bg-amber-50 p-3 text-sm font-semibold text-amber-900">
            Your plan ends after {{ plan.endsOnText }}. We keep visiting until then.
          </p>
          <div v-else-if="plan.pause" class="mt-3 rounded-2xl bg-primary-soft p-3 text-sm text-primary">
            <p class="font-semibold">Paused from {{ plan.pause.startsOnText }} until {{ plan.pause.resumesOnText }}.</p>
            <AppButton v-if="plan.pause.needsConfirmation && !plan.pause.isConfirmed" class="mt-3" @click="confirmResume">
              Confirm restart on {{ plan.pause.resumesOnText }}
            </AppButton>
            <p v-else-if="plan.pause.isConfirmed" class="mt-1">You confirmed this date.</p>
          </div>
          <p v-if="plan.pendingChangeText" class="mt-3 rounded-2xl bg-primary-soft p-3 text-sm text-primary">
            Your plan changes on {{ plan.pendingChangeText }}.
          </p>
          <div v-if="!plan.isEnding" class="mt-4 grid gap-3 sm:grid-cols-3">
            <router-link :to="{ path: '/portal/account/plan/pause', query: { plan: plan.id } }" class="block">
              <AppButton variant="secondary" :disabled="Boolean(plan.pause)">Pause</AppButton>
            </router-link>
            <router-link :to="{ path: '/portal/account/plan/change', query: { plan: plan.id } }" class="block">
              <AppButton variant="secondary" :disabled="Boolean(plan.pendingChangeText)">Change plan</AppButton>
            </router-link>
            <router-link :to="{ path: '/portal/account/plan/cancel', query: { plan: plan.id } }" class="block">
              <AppButton variant="secondary">Cancel</AppButton>
            </router-link>
          </div>
        </AppCard>
      </div>
    </AsyncState>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
