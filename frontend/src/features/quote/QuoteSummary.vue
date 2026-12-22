<script setup lang="ts">
import { computed } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import { formatLineAmount, formatMoney } from "@/data/useQuote";
import type { SharedQuote } from "@/types";
import { getPayments, type getTotals } from "./quoteTotals";

// The card beside the lines on a desktop, and the bar at the bottom of a phone
const props = defineProps<{ quote: SharedQuote; totals: ReturnType<typeof getTotals>; inPortal: boolean }>();
const emit = defineEmits<{ accept: []; decline: [] }>();

const isOpen = computed(() => props.quote.status === "open");
const payments = computed(() => getPayments(props.quote, props.totals.total));
const note = computed(() => {
  if (props.quote.isUpgrade) return "Nothing to pay today. Your new price starts from your next billing date.";
  if (props.quote.kind === "plan") return "Nothing to pay today. Your plan is billed each month.";
  const { deposit, saving, hasPrepay, isFullPayment } = payments.value;
  if (deposit <= 0) return "";
  const start = isFullPayment ? `Pay ${formatMoney(deposit)} in full to start` : `Pay a ${props.quote.depositPercent}% deposit (${formatMoney(deposit)}) to start`;
  return hasPrepay ? `${start}, or Pre-pay and save ${formatMoney(saving)}.` : `${start}.`;
});
const totalLabel = computed(() => {
  if (props.quote.isUpgrade) return "New price each month";
  return props.quote.kind === "plan" ? "First payment" : "Total";
});
</script>

<template>
  <aside class="md:sticky md:top-6">
    <div class="card-shadow overflow-hidden rounded-3xl bg-white">
      <div class="p-6">
        <h2 class="text-lg font-black text-primary">Your quote</h2>
        <ul class="mt-4 space-y-2.5 text-sm">
          <li v-for="line in totals.chosen" :key="line.id" class="flex justify-between gap-3"><span class="text-stone-600">{{ line.name }}</span><span class="shrink-0 font-bold tabular-nums text-primary">{{ formatLineAmount(line.amount) }}</span></li>
        </ul>
        <dl class="mt-5 space-y-2 border-t border-primary/8 pt-4 text-sm">
          <template v-if="quote.kind === 'plan'">
            <div class="flex justify-between text-stone-600"><dt>Monthly</dt><dd class="font-bold tabular-nums text-primary"><MovingAmount :amount="totals.monthly" :format="formatMoney" /></dd></div>
            <div v-if="totals.once > 0" class="flex justify-between text-stone-600" data-testid="quote-once-off"><dt>Once off</dt><dd class="font-bold tabular-nums text-primary"><MovingAmount :amount="totals.once" :format="formatMoney" /></dd></div>
          </template>
          <div class="flex items-end justify-between"><dt class="font-bold text-primary">{{ totalLabel }}</dt><dd class="text-3xl font-black tabular-nums tracking-tight text-primary" data-testid="quote-total"><MovingAmount :amount="totals.total" :format="formatMoney" /></dd></div>
        </dl>
        <p class="mt-2 text-xs text-stone-500">{{ isOpen && note ? `No VAT is added. ${note}` : "No VAT is added." }}</p>
        <a v-if="quote.pdfUrl" :href="quote.pdfUrl" class="mt-3 inline-flex min-h-11 items-center gap-2 text-sm font-bold text-primary hover:underline" data-testid="quote-pdf"><AppIcon name="download" :size="17" />Download PDF</a>
      </div>
      <div v-if="isOpen" class="hidden space-y-1 bg-primary-soft/60 p-4 md:block">
        <AppButton data-testid="quote-accept-open" @click="emit('accept')">Accept quote<AppIcon name="arrow" :size="17" /></AppButton>
        <button type="button" class="min-h-11 w-full text-sm font-bold text-primary/60 hover:text-primary" data-testid="quote-decline-open" @click="emit('decline')">Not for me</button>
      </div>
    </div>
    <p v-if="isOpen && quote.kind === 'once'" class="mt-3 flex items-center justify-center gap-2 text-xs text-stone-500"><AppIcon name="lock" :size="13" />Secure payments by Paystack</p>

    <div v-if="isOpen" class="safe-bottom fixed inset-x-0 bottom-0 z-30 border-t border-primary/10 bg-white/95 px-4 pt-3 backdrop-blur-xl md:hidden">
      <div class="flex items-center justify-between gap-4">
        <div>
          <p class="text-xs font-bold text-primary/55">{{ totalLabel }}</p>
          <p class="text-2xl font-black tabular-nums tracking-tight text-primary" data-testid="quote-total-mobile"><MovingAmount :amount="totals.total" :format="formatMoney" /></p>
        </div>
        <div class="w-40"><AppButton data-testid="quote-accept-open-mobile" @click="emit('accept')">Accept<AppIcon name="arrow" :size="17" /></AppButton></div>
      </div>
      <button type="button" class="min-h-11 w-full text-sm font-bold text-primary/60" data-testid="quote-decline-open-mobile" @click="emit('decline')">Not for me</button>
    </div>
  </aside>
</template>
