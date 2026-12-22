<script setup lang="ts">
import { computed, ref, watch } from "vue";
import ThumbPage from "@/components/ThumbPage.vue";
import AppCard from "@/components/AppCard.vue";
import AppDatePicker from "@/components/AppDatePicker.vue";
import ListRow from "@/components/ListRow.vue";
import AppIcon from "@/components/AppIcon.vue";
import { useIsByTransfer } from "@/data/useCustomers";
import { usePaymentMethod } from "@/data/usePayments";
import { describeBillingDay, getBillingDayFromDate, getNextBillingDate, getTomorrow, useBillingDay, useUpdateBillingDay } from "@/data/useBillingDay";

const billingDay = useBillingDay();
const card = usePaymentMethod();
const isByTransfer = useIsByTransfer();
// Only once the read says there is no card, so a customer with a card never sees the prompt flash. Frappe sends no
// `message` when there is no card, so the answer is undefined, not null
const hasNoCard = computed(() => !isByTransfer.value && card.fetched && card.data == null && !card.loading && !card.error);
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
  <ThumbPage align-top>
    <!-- Adding a card is a payment of R1, so the prompt says so before the customer starts (owner, 2026-12-03) -->
    <router-link
      v-if="hasNoCard"
      to="/portal/account/payments/card"
      class="mb-5 flex items-center gap-4 rounded-3xl bg-primary p-5 text-white shadow-lg shadow-primary/15 transition hover:bg-primary/95 active:scale-[0.99]"
      data-testid="payments-add-card"
    >
      <span class="grid size-12 shrink-0 place-items-center rounded-2xl bg-accent text-primary"><AppIcon name="card" /></span>
      <span class="min-w-0 flex-1">
        <span class="block text-base font-black">Add a card</span>
        <span class="mt-0.5 block text-sm leading-5 text-white/75">A R1 card check saves it. The R1 comes off your next invoice.</span>
      </span>
      <AppIcon name="arrow" :size="18" class="shrink-0 text-accent" />
    </router-link>
    <AppCard class="!py-1">
      <ListRow v-if="!isByTransfer" label="Pay current invoice" icon="card" to="/portal/account/payments/checkout" />
      <ListRow label="Transactions" icon="calendar" to="/portal/account/payments/transactions" />
      <ListRow v-if="!isByTransfer" label="Active card" icon="card" to="/portal/account/payments/card" />
    </AppCard>
    <p v-if="isByTransfer" class="mt-4 text-sm text-stone-600" data-testid="pays-by-eft">You pay by EFT. Each invoice can be downloaded under Transactions.</p>
    <AppCard v-else class="mt-5" data-testid="billing-date-card">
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
