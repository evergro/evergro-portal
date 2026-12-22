<script setup lang="ts">
import AppButton from "@/components/AppButton.vue";
import { getPhoneLink, getWhatsappLink, useSupport } from "@/data/useSupport";
import { useCancelPause, useConfirmResume, useResumeEarly } from "@/data/usePlan";
import type { PropertyPlan } from "@/types";

const props = defineProps<{ plan: PropertyPlan; propertyId: string }>();
const emit = defineEmits<{ changed: [message: string] }>();

const support = useSupport();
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
      <p class="mt-4 border-t border-primary/10 pt-3 text-center text-sm text-stone-600" data-testid="stop-plan">
        To stop your plan, <a v-if="support.data?.phone" :href="getPhoneLink(support.data.phone)" class="font-bold text-primary underline">call</a><template v-else>call</template>
        or <a v-if="support.data?.whatsapp" :href="getWhatsappLink(support.data.whatsapp)" target="_blank" rel="noopener" class="font-bold text-primary underline">WhatsApp</a><template v-else>WhatsApp</template> us.
      </p>
    </div>
  </div>
</template>
