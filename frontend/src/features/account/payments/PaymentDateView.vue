<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Select } from "frappe-ui";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { describePaymentDate, getOrdinal, useBillingDay, useUpdateBillingDay } from "@/data/useBillingDay";

const billingDay = useBillingDay();
const update = useUpdateBillingDay();
const chosen = ref<number | null>(null);
const toast = ref("");

const options = Array.from({ length: 28 }, (_, index) => ({ label: `The ${getOrdinal(index + 1)}`, value: index + 1 }));
const isChanged = computed(() => chosen.value !== null && chosen.value !== billingDay.data?.day);
const errorMessage = computed(() => (update.error ? ((update.error as { messages?: string[] }).messages?.[0] ?? "We couldn’t save your payment date. Please try again.") : ""));

watch(
  () => billingDay.data,
  (state) => {
    if (state) chosen.value = state.day;
  },
  { immediate: true },
);

async function save() {
  if (!chosen.value) return;
  const state = await update.submit({ day: chosen.value });
  if (state) billingDay.setData(state);
  toast.value = "Your payment date was saved";
  window.setTimeout(() => (toast.value = ""), 2200);
}
</script>

<template>
  <ThumbPage max-width="max-w-lg">
    <AsyncState :resource="billingDay">
      <AppCard v-if="billingDay.data">
        <p class="text-sm font-bold text-stone-500">Your payment date</p>
        <p class="mt-1 text-xl font-black text-primary" data-testid="payment-date-current">{{ describePaymentDate(billingDay.data.day) }}</p>
        <p class="mt-3 text-sm leading-6 text-stone-600">Invoices made from now on are due on this day. Invoices you already have keep their date.</p>
        <form v-if="billingDay.data.canChange" class="mt-6" novalidate @submit.prevent="save">
          <Select v-model="chosen" class="w-full" :options="options" placeholder="Choose a day" aria-label="Payment date" data-testid="payment-date-select" />
          <div class="mt-4"><AppButton type="submit" :disabled="update.loading || !isChanged">{{ update.loading ? "Saving…" : "Save" }}</AppButton></div>
          <p v-if="errorMessage" role="alert" class="mt-3 text-sm font-bold text-red-700">{{ errorMessage }}</p>
        </form>
        <p v-else-if="billingDay.data.reason" class="mt-6 rounded-2xl bg-primary-soft p-4 text-sm font-semibold text-primary" data-testid="payment-date-reason">
          {{ billingDay.data.reason }}
        </p>
      </AppCard>
    </AsyncState>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
