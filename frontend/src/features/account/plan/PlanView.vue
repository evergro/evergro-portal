<script setup lang="ts">
import ThumbPage from "@/components/ThumbPage.vue";
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AlsoNotifyForm from "./AlsoNotifyForm.vue";
import AsyncState from "@/components/AsyncState.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { formatRand, useCancelPause, useConfirmResume, usePlans, useResumeEarly } from "@/data/usePlan";

const plans = usePlans();
const confirm = useConfirmResume();
const cancelPause = useCancelPause();
const resumeEarly = useResumeEarly();
const toast = ref("");

function showToast(message: string) {
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2500);
}

async function onAlsoNotifySaved(message: string) {
  await plans.reload();
  showToast(message);
}

async function endPause(action: typeof cancelPause, subscription: string, message: string) {
  await action.submit({ subscription });
  await plans.reload();
  showToast(message);
}

async function confirmResume() {
  await confirm.submit({ subscription: plans.data?.find((plan) => plan.pause)?.id });
  await plans.reload();
  showToast("Thank you. Your restart date is confirmed.");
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
            <AppButton
              v-if="plan.pause.canCancel"
              variant="secondary"
              class="mt-3"
              data-testid="cancel-pause"
              :disabled="cancelPause.loading"
              @click="endPause(cancelPause, plan.id, 'Your pause is cancelled. Visits carry on as before.')"
            >
              Cancel the pause
            </AppButton>
            <AppButton
              v-else-if="plan.pause.earlyResumeOnText"
              variant="secondary"
              class="mt-3"
              data-testid="resume-early"
              :disabled="resumeEarly.loading"
              @click="endPause(resumeEarly, plan.id, 'Your plan restarts early.')"
            >
              Restart on {{ plan.pause.earlyResumeOnText }}
            </AppButton>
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
          <AlsoNotifyForm v-if="!plan.isEnding" :subscription="plan.id" :current="plan.alsoNotify" @saved="onAlsoNotifySaved" />
        </AppCard>
      </div>
    </AsyncState>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
