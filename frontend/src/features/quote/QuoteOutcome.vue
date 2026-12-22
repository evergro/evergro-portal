<script setup lang="ts">
import AppButton from "@/components/AppButton.vue";
import AppIcon from "@/components/AppIcon.vue";
import { formatDay, formatMoney } from "@/data/useQuote";
import type { QuoteAcceptance, SharedQuote } from "@/types";

// What the page says once the quote is no longer open
defineProps<{ quote: SharedQuote; result: QuoteAcceptance | null; busy: boolean; error: string; inPortal: boolean }>();
const emit = defineEmits<{ reopen: []; pay: [] }>();
const payClass = "mt-4 flex min-h-12 w-full items-center justify-center gap-2 rounded-2xl bg-primary px-5 text-sm font-bold text-white md:w-auto md:self-start";
</script>

<template>
  <section v-if="result || quote.status === 'accepted'" class="flex flex-col rounded-3xl border border-primary/15 bg-primary-soft p-6" data-testid="quote-accepted">
    <div class="flex items-start gap-4">
      <span class="grid size-12 shrink-0 place-items-center rounded-full bg-primary text-accent"><AppIcon name="check" :size="24" /></span>
      <div>
        <h2 class="text-xl font-black text-primary">Quote accepted</h2>
        <p v-if="result?.next === 'invite'" class="mt-1 text-sm leading-6 text-primary/80">Your first visit is on {{ formatDay(result.startDate) }}. We emailed you a link to your Evergro portal, where you add your card and see every visit.</p>
        <p v-else-if="result?.next === 'upgrade'" class="mt-1 text-sm leading-6 text-primary/80" data-testid="quote-upgraded">Your new plan starts on {{ formatDay(result.startDate) }}, with your next bill. Until then nothing changes. We have sent you a message.</p>
        <p v-else-if="quote.lapsedBalance" class="mt-1 text-sm leading-6 text-primary/80" data-testid="quote-lapsed">Your Pre-pay discount has lapsed. You can still pay the full price.</p>
        <p v-else class="mt-1 text-sm leading-6 text-primary/80">Thank you. We'll confirm your first visit within one working day.</p>
      </div>
    </div>
    <p v-if="quote.lapsedBalance && error" role="alert" class="mt-3 text-sm font-semibold text-red-700">{{ error }}</p>
    <button v-if="quote.lapsedBalance" type="button" :class="payClass" :disabled="busy" data-testid="quote-pay-balance" @click="emit('pay')">{{ busy ? "One moment…" : `Pay ${formatMoney(quote.lapsedBalance)}` }}<AppIcon name="arrow" :size="17" /></button>
    <a v-else-if="result?.url || quote.depositUrl" :href="result?.url ?? quote.depositUrl ?? ''" :class="payClass" data-testid="quote-pay-deposit">{{ result?.deposit ? `Pay ${formatMoney(result.deposit)}` : "Finish your payment" }}<AppIcon name="arrow" :size="17" /></a>
    <router-link v-else-if="inPortal" to="/portal/schedule" :class="payClass">View my schedule</router-link>
  </section>

  <section v-else-if="quote.status === 'declined'" class="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-primary/10 bg-white p-6" data-testid="quote-declined">
    <div>
      <h2 class="text-xl font-black text-primary">Quote declined</h2>
      <p class="mt-1 text-sm text-stone-500">{{ quote.canReopen ? "Changed your mind? You can reopen it while it is still valid." : "It is no longer valid. Contact us for a new one." }}</p>
      <p v-if="error" role="alert" class="mt-2 text-sm font-semibold text-red-700">{{ error }}</p>
    </div>
    <div v-if="quote.canReopen" class="w-full md:w-48"><AppButton :disabled="busy" data-testid="quote-reopen" @click="emit('reopen')">Reopen quote</AppButton></div>
  </section>

  <section v-else-if="quote.status === 'closed'" class="rounded-3xl border border-primary/10 bg-white p-6" data-testid="quote-closed">
    <h2 class="text-xl font-black text-primary">This quote is closed</h2>
    <p class="mt-1 text-sm text-stone-500">Please call or WhatsApp us from Support and we will send you a new one.</p>
  </section>
</template>
