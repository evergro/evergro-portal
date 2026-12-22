<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { useCancelInfo, useCancelPlan } from "@/data/usePlan";
import PlanSummary from "./PlanSummary.vue";

const { plan, propertyId } = defineProps<{ plan: string; propertyId: string }>();
const info = useCancelInfo(plan);
const cancel = useCancelPlan();
const reason = ref("");
const isAsking = ref(false);
const isDone = ref(false);
const propertyPath = computed(() => `/portal/account/properties/${propertyId}`);
const rows = computed(() => {
  const data = info.data;
  if (!data) return [];
  const lines = [`We keep visiting until ${data.lastVisitsOnText}.`];
  if (data.lastBillOnText) lines.push(`Your last bill is dated ${data.lastBillOnText}. There is no refund for the rest of that month.`);
  lines.push("You pay nothing after that.");
  return lines;
});
const error = computed(() => (cancel.error as { messages?: string[] } | null)?.messages?.[0] ?? (cancel.error ? "We could not cancel the plan. Please try again." : ""));

async function confirm() {
  isAsking.value = false;
  await cancel.submit({ subscription: plan, reason: reason.value });
  isDone.value = true;
}
</script>

<template>
  <ThumbPage max-width="max-w-3xl" align-top>
    <AsyncState :resource="info">
      <AppCard v-if="isDone" data-testid="cancel-done">
        <p class="text-xl font-extrabold text-primary">Your plan is cancelled</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">We keep visiting until {{ info.data?.lastVisitsOnText }}. You pay nothing more after your last bill. We have sent you a message.</p>
        <router-link :to="propertyPath" class="mt-5 block"><AppButton>Back to my property</AppButton></router-link>
      </AppCard>
      <div v-else-if="info.data" class="space-y-4">
        <AppCard v-if="info.data.canPause" class="!border-primary/20 !bg-primary-soft" data-testid="cancel-pause-first">
          <p class="text-lg font-extrabold text-primary">Need a break instead?</p>
          <p class="mt-1 text-sm leading-6 text-stone-600">You can pause for a few months and keep your plan.</p>
          <router-link :to="{ path: `${propertyPath}/pause`, query: { plan } }" class="mt-4 block"><AppButton>Pause instead</AppButton></router-link>
        </AppCard>
        <PlanSummary :title="`If you cancel ${info.data.property}`" :rows="rows" />
        <AppCard>
          <fieldset>
            <legend class="text-lg font-extrabold text-primary">Why are you leaving?</legend>
            <p class="mt-1 text-sm text-stone-600">This helps us do better. Pick one.</p>
            <div class="mt-3 grid gap-2">
              <label
                v-for="item in info.data.reasons"
                :key="item"
                class="flex min-h-12 cursor-pointer items-center gap-3 rounded-2xl border border-primary/10 px-4 text-sm font-semibold text-stone-700 has-[:checked]:border-primary has-[:checked]:bg-primary-soft has-[:checked]:text-primary"
              >
                <input v-model="reason" type="radio" name="reason" :value="item" class="size-5 accent-primary" />
                {{ item }}
              </label>
            </div>
          </fieldset>
        </AppCard>
        <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
        <div class="space-y-3 border-t border-primary/10 pt-5">
          <router-link :to="propertyPath" class="block"><AppButton>Keep my plan</AppButton></router-link>
          <AppButton variant="destructive" :disabled="!reason || cancel.loading" @click="isAsking = true">
            <AppIcon name="trash" :size="16" />Cancel my plan
          </AppButton>
          <p v-if="!reason" class="text-center text-xs text-stone-500">Pick a reason above to cancel.</p>
        </div>
        <ConfirmDialog
          :open="isAsking"
          title="Cancel your plan?"
          :message="`We keep visiting until ${info.data.lastVisitsOnText}. After that your plan ends.`"
          confirm-label="Yes, cancel"
          cancel-label="Keep my plan"
          @close="isAsking = false"
          @confirm="confirm"
        />
      </div>
    </AsyncState>
  </ThumbPage>
</template>
