<script setup lang="ts">
import AppButton from "@/components/AppButton.vue";
import { useCancelPause, useConfirmResume, useResumeEarly } from "@/data/usePlan";
import type { PropertyPlan } from "@/types";

const props = defineProps<{ plan: PropertyPlan; propertyId: string }>();
const emit = defineEmits<{ changed: [message: string] }>();

const confirm = useConfirmResume();
const cancelPause = useCancelPause();
const resumeEarly = useResumeEarly();
const base = `/portal/account/properties/${encodeURIComponent(props.propertyId)}`;

async function run(action: typeof confirm, message: string) {
  await action.submit({ subscription: props.plan.subscription });
  emit("changed", message);
}
</script>

<template>
  <div class="mt-3" data-testid="plan-actions">
    <p v-if="plan.isEnding" class="rounded-2xl bg-amber-50 p-3 text-sm font-semibold text-amber-900">
      Your plan ends after {{ plan.endsOnText }}. We keep visiting until then.
    </p>
    <div v-else-if="plan.pause" class="rounded-2xl bg-primary-soft p-3 text-sm text-primary">
      <p class="font-semibold">Paused from {{ plan.pause.startsOnText }} until {{ plan.pause.resumesOnText }}.</p>
      <AppButton v-if="plan.pause.needsConfirmation && !plan.pause.isConfirmed" class="mt-3" @click="run(confirm, 'Thank you. Your restart date is confirmed.')">
        Confirm restart on {{ plan.pause.resumesOnText }}
      </AppButton>
      <p v-else-if="plan.pause.isConfirmed" class="mt-1">You confirmed this date.</p>
      <AppButton v-if="plan.pause.canCancel" variant="secondary" class="mt-3" data-testid="cancel-pause" :disabled="cancelPause.loading" @click="run(cancelPause, 'Your pause is cancelled. Visits carry on as before.')">
        Cancel the pause
      </AppButton>
      <AppButton v-else-if="plan.pause.earlyResumeOnText" variant="secondary" class="mt-3" data-testid="resume-early" :disabled="resumeEarly.loading" @click="run(resumeEarly, 'Your plan restarts early.')">
        Restart on {{ plan.pause.earlyResumeOnText }}
      </AppButton>
    </div>
    <p v-if="plan.pendingChangeText" class="mt-3 rounded-2xl bg-primary-soft p-3 text-sm text-primary">Your plan changes on {{ plan.pendingChangeText }}.</p>
    <div v-if="!plan.isEnding" class="mt-3 grid gap-3 sm:grid-cols-3">
      <router-link :to="{ path: `${base}/pause`, query: { plan: plan.subscription } }" class="block">
        <AppButton variant="secondary" :disabled="Boolean(plan.pause)">Pause</AppButton>
      </router-link>
      <router-link :to="{ path: `${base}/change`, query: { plan: plan.subscription } }" class="block">
        <AppButton variant="secondary" :disabled="Boolean(plan.pendingChangeText)">Change plan</AppButton>
      </router-link>
      <router-link :to="{ path: `${base}/cancel`, query: { plan: plan.subscription } }" class="block">
        <AppButton variant="secondary">Cancel</AppButton>
      </router-link>
    </div>
  </div>
</template>
