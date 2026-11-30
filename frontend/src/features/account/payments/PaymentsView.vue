<script setup lang="ts">
import { computed, ref, watch } from "vue";
import ThumbPage from "@/components/ThumbPage.vue";
import AppCard from "@/components/AppCard.vue";
import AppDatePicker from "@/components/AppDatePicker.vue";
import ListRow from "@/components/ListRow.vue";
import { describeBillingDay, getBillingDayFromDate, getNextBillingDate, getTomorrow, useBillingDay, useUpdateBillingDay } from "@/data/useBillingDay";

const billingDay = useBillingDay();
const update = useUpdateBillingDay();
const pickedDate = ref("");
const tomorrow = getTomorrow();

// A day that is already set shows as its next date, in words, in the picker
watch(
  () => billingDay.data?.day,
  (day) => {
    pickedDate.value = day ? getNextBillingDate(day) : "";
  },
  { immediate: true },
);

// A failed save is an error. A limit is only a note
const saveError = computed(() =>
  update.error ? ((update.error as { messages?: string[] }).messages?.[0] ?? "We couldn’t save your billing date. Please try again.") : "",
);
const limitNote = computed(() => (billingDay.data?.canChange === false && !saveError.value ? (billingDay.data.reason ?? "") : ""));
const dayInWords = computed(() => (billingDay.data?.day ? describeBillingDay(billingDay.data.day) : undefined));

// Picking a date saves its day of the month straight away
async function save(date: string) {
  if (!date || date < tomorrow) return;
  const state = await update.submit({ day: getBillingDayFromDate(date) });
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
    <AppCard class="mt-5" data-testid="billing-date-card">
      <p class="text-sm font-bold text-primary">Billing date</p>
      <p class="mt-1 mb-4 text-sm text-stone-500">Choose your next available billing date.</p>
      <AppDatePicker
        id="billing-date"
        v-model="pickedDate"
        label="Billing date"
        hide-label
        placeholder="Choose your billing date"
        :min="tomorrow"
        :disabled="update.loading || billingDay.data?.canChange === false"
        :error="saveError"
        :display-text="dayInWords"
        @update:model-value="save"
      >
        <template #note>
          <p v-if="limitNote" class="mt-2 text-sm text-stone-500" data-testid="billing-date-note">{{ limitNote }}</p>
        </template>
      </AppDatePicker>
      <p class="mt-2 text-xs text-stone-400">Today and past dates aren’t available.</p>
    </AppCard>
  </ThumbPage>
</template>
