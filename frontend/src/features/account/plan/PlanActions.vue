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
    <div v-if="!plan.isEnding" class="mt-4">
      <div class="grid grid-cols-2 gap-3">
        <router-link v-if="!plan.pause" :to="{ path: `${base}/pause`, query: { plan: plan.subscription } }" class="block"><AppButton variant="secondary">Pause</AppButton></router-link>
        <AppButton v-else variant="secondary" disabled>Pause</AppButton>
        <router-link v-if="!plan.pendingChangeText" :to="{ path: `${base}/change`, query: { plan: plan.subscription } }" class="block"><AppButton variant="secondary">Change plan</AppButton></router-link>
        <AppButton v-else variant="secondary" disabled>Change plan</AppButton>
      </div>
      <!-- Cancel is a quiet text link below a rule, so it is never tapped by mistake next to Pause -->
      <div class="mt-4 border-t border-primary/10 pt-3 text-center">
        <router-link :to="{ path: `${base}/cancel`, query: { plan: plan.subscription } }" class="inline-flex min-h-11 items-center px-3 text-sm font-bold text-red-700 underline-offset-4 hover:underline">Cancel plan</router-link>
      </div>
    </div>
  </div>
</template>
