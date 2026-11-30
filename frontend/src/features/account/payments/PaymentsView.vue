<script setup lang="ts">
import { computed, ref } from "vue";
import ThumbPage from "@/components/ThumbPage.vue";
import AppCard from "@/components/AppCard.vue";
import ListRow from "@/components/ListRow.vue";
import { describePaymentDate, getBillingDayFromDate, getTomorrow, useBillingDay, useUpdateBillingDay } from "@/data/useBillingDay";

const billingDay = useBillingDay();
const update = useUpdateBillingDay();
const pickedDate = ref("");
const tomorrow = getTomorrow();

const currentSetting = computed(() => {
  const day = billingDay.data?.day ?? null;
  return day ? `Your invoices fall due on ${describePaymentDate(day).toLowerCase()}` : "Your invoices fall due when each invoice is made";
});
const refusal = computed(() => {
  if (update.error) return (update.error as { messages?: string[] }).messages?.[0] ?? "We couldn’t save your payment date. Please try again.";
  return billingDay.data?.canChange === false ? billingDay.data.reason : "";
});

// Picking a date saves its day of the month straight away
async function save() {
  if (!pickedDate.value || pickedDate.value < tomorrow) return;
  const state = await update.submit({ day: getBillingDayFromDate(pickedDate.value) });
  if (state) billingDay.setData(state);
}
</script>

<template>
  <ThumbPage>
    <AppCard class="!py-1">
      <ListRow label="Pay Current Invoice" icon="card" to="/portal/account/payments/checkout" />
      <ListRow label="Transactions" icon="calendar" to="/portal/account/payments/transactions" />
      <ListRow label="Active Card" icon="card" to="/portal/account/payments/card" />
    </AppCard>
    <AppCard class="mt-5">
      <p class="text-sm font-bold text-primary">Payment date</p>
      <p class="mt-1 text-sm text-stone-500">Choose your next available payment date.</p>
      <input
        v-model="pickedDate"
        type="date"
        :min="tomorrow"
        :disabled="update.loading || billingDay.data?.canChange === false"
        aria-label="Payment date"
        data-testid="payment-date-input"
        class="mt-4 min-h-12 w-full rounded-2xl border border-primary/12 bg-stone-50 px-4 text-sm text-primary outline-none focus:border-primary"
        @change="save"
      />
      <p class="mt-2 text-xs text-stone-400">Today and past dates aren’t available.</p>
      <p v-if="billingDay.data" class="mt-3 text-sm font-semibold text-primary" data-testid="payment-date-current">{{ currentSetting }}</p>
      <p v-if="refusal" role="alert" class="mt-2 text-sm font-bold text-red-700" data-testid="payment-date-reason">{{ refusal }}</p>
    </AppCard>
  </ThumbPage>
</template>
