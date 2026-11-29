<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { getOldestUnpaidInvoice, useStartInvoicePayment, useTransactions } from "@/data/usePayments";
import { useCheckoutFrame } from "./useCheckoutFrame";

// The checkout itself is the frappe_paystack page in a frame, so guests paying from an email see the same page
const route = useRoute();
const router = useRouter();
const invoice = computed(() => (typeof route.query.invoice === "string" ? route.query.invoice : ""));
const checkout = useStartInvoicePayment();
const frame = ref<HTMLIFrameElement>();
const { height, isOverlayOpen, isPaid } = useCheckoutFrame(frame);

// "Pay current invoice" comes without an invoice: open the oldest unpaid one, so a refresh keeps the place
const transactions = invoice.value ? null : useTransactions();
const hasNothingToPay = computed(() => !!transactions?.data && !getOldestUnpaidInvoice(transactions.data));
watch(
  () => transactions?.data,
  (rows) => {
    const oldest = rows && getOldestUnpaidInvoice(rows);
    if (oldest) router.replace({ query: { invoice: oldest } });
  },
);
watch(invoice, (name) => name && checkout.submit({ invoice: name }), { immediate: true });

const frameUrl = computed(() => (checkout.data ? `${checkout.data.url}?embed=1` : ""));
const errorText = computed(() => {
  const error = checkout.error as { exc_type?: string; messages?: string[] } | null;
  if (error?.exc_type === "InvoiceAlreadyPaid") return "This invoice is already paid. Thank you.";
  return "We couldn’t load this invoice. Please try again.";
});
</script>

<template>
  <div class="mx-auto max-w-6xl px-4 pt-6 md:px-8 md:pt-10">
    <div v-if="isPaid" class="mx-auto max-w-xl py-10 md:py-20">
      <AppCard class="text-center">
        <span class="mx-auto grid size-16 place-items-center rounded-full bg-primary text-white">
          <AppIcon name="check" :size="28" />
        </span>
        <p class="mt-6 text-xs font-bold tracking-[0.16em] text-primary/45 uppercase">Payment received</p>
        <h1 class="mt-2 text-3xl font-black tracking-tight text-primary">Thank you.</h1>
        <p class="mx-auto mt-3 max-w-sm text-sm leading-6 text-stone-600">
          We’ll email your receipt for {{ invoice }} shortly.
        </p>
        <router-link to="/portal/account/payments/transactions" class="mt-7 block">
          <AppButton>Back to transactions</AppButton>
        </router-link>
      </AppCard>
    </div>

    <div v-else-if="hasNothingToPay || checkout.error" class="mx-auto max-w-lg py-16 text-center">
      <AppCard>
        <p class="text-xl font-black text-primary">{{ hasNothingToPay ? "Nothing to pay" : "Invoice unavailable" }}</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">
          {{ hasNothingToPay ? "All your invoices are paid. Thank you." : errorText }}
        </p>
        <router-link to="/portal/account/payments/transactions" class="mt-6 block">
          <AppButton variant="secondary">Back to transactions</AppButton>
        </router-link>
      </AppCard>
    </div>

    <p v-else-if="!frameUrl" role="status" class="py-8 text-center text-sm font-bold text-primary/50">Loading…</p>

    <iframe
      v-else
      ref="frame"
      :src="frameUrl"
      title="Secure payment"
      data-testid="checkout-frame"
      class="w-full border-0 bg-transparent"
      :class="isOverlayOpen ? 'fixed inset-0 z-50 !h-dvh' : 'block'"
      :style="{ height: `${height}px` }"
    />
  </div>
</template>
