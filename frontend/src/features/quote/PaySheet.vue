<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import { formatMoney } from "@/data/useQuote";
import type { SharedQuote } from "@/types";
import { getPayments, getPrepayWarning, type Payment } from "./quoteTotals";
import QuoteSheet from "./QuoteSheet.vue";

const props = defineProps<{ quote: SharedQuote; total: number; busy: boolean; error: string }>();
const emit = defineEmits<{ close: []; accept: [values: { accepted_by: string; payment: Payment }] }>();

const payment = ref<Payment>("deposit");
const acceptedBy = ref(props.quote.acceptName);
const isNameMissing = ref(false);
const isTermsShown = ref(false);
const payments = computed(() => getPayments(props.quote, props.total));
const choices = computed(() => {
  const { deposit, prepay, saving, hasPrepay, isFullPayment } = payments.value;
  const first = isFullPayment
    ? { id: "deposit" as Payment, title: "Pay in full", text: "Nothing left to pay when the work is done", amount: deposit, badge: "", warning: "" }
    : { id: "deposit" as Payment, title: "Pay a deposit", text: `${props.quote.depositPercent}% now, ${formatMoney(props.total - deposit)} when the work is done`, amount: deposit, badge: "", warning: "" };
  const list = [first];
  if (hasPrepay) list.push({ id: "prepay", title: "Pre-pay", text: `${props.quote.prepayPercent}% off, nothing left to pay`, amount: prepay, badge: `Save ${formatMoney(saving)}`, warning: getPrepayWarning(props.quote.prepayUnpaidDays) });
  return list;
});
const payNow = computed(() => choices.value.find((choice) => choice.id === payment.value)?.amount ?? 0);

function send() {
  isNameMissing.value = !acceptedBy.value.trim();
  if (!isNameMissing.value) emit("accept", { accepted_by: acceptedBy.value, payment: payment.value });
}
</script>

<template>
  <QuoteSheet :title="quote.kind === 'plan' ? 'Start your plan' : 'Accept your quote'" :subtitle="quote.kind === 'plan' ? 'Nothing to pay now. We book your first visit and email you a link to your portal.' : 'Choose how much to pay today.'" @close="emit('close')">
    <div v-if="quote.kind === 'once' && payNow > 0" class="space-y-3" role="radiogroup" aria-label="Payment option">
      <button v-for="choice in choices" :key="choice.id" type="button" role="radio" :aria-checked="payment === choice.id" :data-testid="`quote-pay-${choice.id}`" class="relative flex min-h-20 w-full items-center gap-4 rounded-2xl border p-4 text-left transition" :class="payment === choice.id ? 'border-primary bg-primary-soft ring-2 ring-primary' : 'border-primary/12'" @click="payment = choice.id">
        <span v-if="choice.badge" class="absolute -top-2.5 right-4 rounded-full bg-accent px-2.5 py-0.5 text-[0.7rem] font-extrabold text-primary">{{ choice.badge }}</span>
        <span class="grid size-6 shrink-0 place-items-center rounded-full border-2" :class="payment === choice.id ? 'border-primary bg-primary text-white' : 'border-primary/25'"><AppIcon v-if="payment === choice.id" name="check" :size="13" /></span>
        <span class="flex-1"><span class="block font-extrabold text-primary">{{ choice.title }}</span><span class="text-sm text-stone-500">{{ choice.text }}</span><span v-if="choice.warning" class="mt-1 block text-xs font-semibold leading-5 text-primary/70" data-testid="quote-prepay-warning">{{ choice.warning }}</span></span>
        <span class="text-lg font-black tabular-nums text-primary">{{ formatMoney(choice.amount) }}</span>
      </button>
    </div>
    <label class="mt-5 block">
      <span class="mb-2 block text-sm font-bold text-primary">Your name</span>
      <input v-model="acceptedBy" maxlength="140" autocomplete="name" data-testid="quote-name" :aria-invalid="isNameMissing" class="min-h-12 w-full rounded-2xl border border-primary/12 bg-stone-50 px-4 text-base text-primary outline-none focus:border-primary" />
    </label>
    <div v-if="quote.terms" class="mt-3">
      <button type="button" class="min-h-11 text-sm font-bold text-primary underline decoration-accent decoration-2 underline-offset-4" :aria-expanded="isTermsShown" data-testid="quote-terms-toggle" @click="isTermsShown = !isTermsShown">{{ isTermsShown ? "Hide the terms" : "Read the terms" }}</button>
      <!-- Cleaned on the server before it is sent -->
      <div v-if="isTermsShown" class="terms mt-2 text-sm leading-6 text-primary/80" data-testid="quote-terms" v-html="quote.terms" />
    </div>
    <p v-if="isNameMissing || error" role="alert" class="mt-3 text-sm font-semibold text-red-700" data-testid="quote-error">{{ isNameMissing ? "Type your full name to accept the quote." : error }}</p>
    <template #footer>
      <AppButton :disabled="busy" data-testid="quote-accept-button" @click="send"><AppIcon v-if="payNow > 0" name="lock" :size="17" /><template v-if="busy">One moment…</template><template v-else-if="payNow > 0">Pay <MovingAmount :amount="payNow" :format="formatMoney" on-dark /></template><template v-else>Accept quote</template></AppButton>
      <p class="pt-3 text-center text-xs text-stone-500">By accepting you agree to the terms of this quote.</p>
    </template>
  </QuoteSheet>
</template>

<style scoped>
.terms :deep(p) { margin-top: 0.25rem; }
</style>
