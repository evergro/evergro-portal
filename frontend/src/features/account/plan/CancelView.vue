<script setup lang="ts">
import ThumbPage from "@/components/ThumbPage.vue";
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";
import { useCancelInfo, useCancelPlan } from "@/data/usePlan";

const { plan, propertyId } = defineProps<{ plan: string; propertyId: string }>();
const info = useCancelInfo(plan);
const cancel = useCancelPlan();
const reason = ref("");
const isAsking = ref(false);
const isDone = ref(false);
const error = computed(() => (cancel.error as { messages?: string[] } | null)?.messages?.[0] ?? (cancel.error ? "We could not cancel the plan. Please try again." : ""));

async function confirm() {
  isAsking.value = false;
  await cancel.submit({ subscription: plan, reason: reason.value });
  isDone.value = true;
}
</script>

<template>
  <ThumbPage max-width="max-w-3xl">
    <AsyncState :resource="info">
      <AppCard v-if="isDone" data-testid="cancel-done">
        <p class="text-xl font-extrabold text-primary">Your plan is cancelled</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">We keep visiting until {{ info.data?.lastVisitsOnText }}. You pay nothing more after your last bill. We have sent you a message.</p>
        <router-link :to="`/portal/account/properties/${propertyId}`" class="mt-5 block"><AppButton>Back to my property</AppButton></router-link>
      </AppCard>
      <div v-else-if="info.data" class="space-y-4">
        <AppCard v-if="info.data.canPause" data-testid="cancel-pause-first">
          <p class="text-lg font-extrabold text-primary">Need a break instead?</p>
          <p class="mt-1 text-sm text-stone-600">You can pause for a few months and keep your plan.</p>
          <router-link :to="{ path: `/portal/account/properties/${propertyId}/pause`, query: { plan } }" class="mt-4 block"><AppButton variant="secondary">Pause instead</AppButton></router-link>
        </AppCard>
        <AppCard>
          <p class="text-lg font-extrabold text-primary">Cancel {{ info.data.property }}</p>
          <ul class="mt-3 space-y-2 text-sm leading-6 text-stone-700">
            <li>We keep visiting until {{ info.data.lastVisitsOnText }}.</li>
            <li v-if="info.data.lastBillOnText">Your last bill is dated {{ info.data.lastBillOnText }}. There is no refund for the rest of that month.</li>
          </ul>
          <fieldset class="mt-4">
            <legend class="text-sm font-bold text-primary">Why are you leaving?</legend>
            <label v-for="item in info.data.reasons" :key="item" class="mt-2 flex min-h-11 items-center gap-3 text-sm text-stone-700">
              <input v-model="reason" type="radio" name="reason" :value="item" class="size-5" />
              {{ item }}
            </label>
          </fieldset>
        </AppCard>
        <p v-if="error" role="alert" class="text-sm font-semibold text-red-700">{{ error }}</p>
        <AppButton variant="danger" :disabled="!reason || cancel.loading" @click="isAsking = true">Cancel my plan</AppButton>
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
