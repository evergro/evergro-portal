<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { formatRand as formatAnyRand } from "@/data/useOfferFlow";
import { getQuoteTotal, useAcceptQuote, useSharedQuote } from "@/data/useSharedQuote";
import SupportMenu from "@/features/promo/components/SupportMenu.vue";
import type { QuoteAcceptance } from "@/types";

// A guest opens a quote from the link in their email (spec 035). The key in the link is checked on every call.
const route = useRoute();
const name = String(route.params.name ?? "");
const key = typeof route.query.key === "string" ? route.query.key : "";
const quote = useSharedQuote(name, key);
const accept = useAcceptQuote();
const ticked = ref<string[]>([]);
const acceptedBy = ref("");
const error = ref("");
const result = ref<QuoteAcceptance | null>(null);

const total = computed(() => (quote.data ? getQuoteTotal(quote.data, ticked.value) : 0));
const formatDate = (day: string | null) => (day ? new Date(`${day}T00:00:00`).toLocaleDateString("en-ZA", { day: "numeric", month: "long", year: "numeric" }) : "");

async function send() {
  error.value = "";
  if (!acceptedBy.value.trim()) {
    error.value = "Type your full name to accept the quote.";
    return;
  }
  try {
    result.value = await accept.submit({ name, key, accepted_by: acceptedBy.value, optional_lines: JSON.stringify(ticked.value), terms_version: quote.data?.termsVersion ?? "" });
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}
const card = "rounded-3xl bg-white p-5 text-primary shadow-xl shadow-black/20 md:p-6";
const buttonClass = "flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent px-6 text-base font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] disabled:opacity-60";
// Every amount on a quote has its cents (spec 041)
const formatRand = (amount: number | null | undefined) => formatAnyRand(amount, true);
</script>

<template>
  <div class="min-h-dvh bg-primary text-white" data-testid="quote-page">
    <header class="safe-top">
      <div class="mx-auto flex h-14 max-w-3xl items-center justify-between px-4 md:h-20 md:px-8">
        <a href="/" aria-label="Evergro home"><BrandLogo on="dark" /></a>
        <SupportMenu dark />
      </div>
    </header>

    <main class="safe-bottom mx-auto flex max-w-3xl flex-col gap-4 px-4 pb-10 md:px-8">
      <p v-if="quote.loading && !quote.data" class="text-white/70">Loading your quote…</p>

      <div v-else-if="quote.error" class="flex flex-col gap-3 py-10" data-testid="quote-invalid">
        <h1 class="text-3xl font-black">This link is not valid</h1>
        <p class="text-white/80">It may have expired, or it was copied only in part. Please call or WhatsApp us from Support and we will send you a new one.</p>
      </div>

      <template v-else-if="quote.data">
        <div>
          <p class="text-sm font-bold text-accent">Quote {{ quote.data.name }}</p>
          <h1 class="mt-1 text-3xl font-black md:text-4xl">Hi {{ quote.data.customerName }}, here is your quote</h1>
          <p class="mt-2 text-sm text-white/75">
            Sent {{ formatDate(quote.data.date) }}<template v-if="quote.data.validTill"> · valid until {{ formatDate(quote.data.validTill) }}</template>
          </p>
          <p v-if="quote.data.property" class="mt-1 flex items-center gap-1.5 text-sm text-white/75"><AppIcon name="pin" :size="15" />{{ quote.data.property }}</p>
        </div>

        <section :class="card" aria-label="What the quote covers">
          <ul class="divide-y divide-primary/10" data-testid="quote-lines">
            <li v-for="line in quote.data.lines" :key="line.id" class="flex items-start gap-3 py-3 first:pt-0">
              <label v-if="line.isOptional && quote.data.status === 'open'" class="flex flex-1 cursor-pointer items-start gap-3">
                <input v-model="ticked" type="checkbox" :value="line.id" class="mt-1 size-5 shrink-0 accent-primary" :data-testid="`quote-optional-${line.id}`" />
                <span class="flex-1"><span class="block font-semibold">{{ line.description }}</span><span class="text-xs font-bold text-primary/60">Optional extra</span></span>
              </label>
              <span v-else class="flex-1">
                <span class="block font-semibold">{{ line.description }}</span>
                <span v-if="line.isOptional" class="text-xs font-bold text-primary/60">Optional extra</span>
              </span>
              <span class="shrink-0 font-bold tabular-nums">{{ formatRand(line.amount) }}</span>
            </li>
          </ul>
          <div class="mt-3 flex items-baseline justify-between border-t-2 border-primary pt-3">
            <span class="font-bold">Total</span>
            <span class="text-2xl font-black tabular-nums" data-testid="quote-total">{{ formatRand(total) }}</span>
          </div>
          <p class="mt-1 text-xs text-primary/60">No VAT is added.</p>
        </section>

        <section v-if="quote.data.terms" :class="card" aria-label="Terms">
          <h2 class="text-lg font-black">Terms</h2>
          <!-- Cleaned on the server before it is sent -->
          <div class="terms mt-2 text-sm leading-6 text-primary/85" data-testid="quote-terms" v-html="quote.data.terms" />
        </section>

        <section v-if="result" :class="card" data-testid="quote-accepted">
          <h2 class="text-xl font-black">Thank you, your quote is accepted</h2>
          <template v-if="result.next === 'deposit'">
            <p class="mt-2 text-sm">Pay the deposit of {{ formatRand(result.deposit) }} to book the work. We will phone you to agree on the day.</p>
            <a :href="result.url!" :class="[buttonClass, 'mt-4']" data-testid="quote-pay-deposit">Pay the deposit<AppIcon name="arrow" :size="18" /></a>
          </template>
          <p v-else-if="result.next === 'invite'" class="mt-2 text-sm">Your first visit is on {{ formatDate(result.startDate ?? null) }}. We emailed you a link to set your password for the Evergro portal, where you add your card and see every visit.</p>
          <p v-else class="mt-2 text-sm">We will phone you to agree on the day.</p>
        </section>

        <section v-else-if="quote.data.status === 'accepted'" :class="card" data-testid="quote-accepted">
          <h2 class="text-xl font-black">This quote is accepted</h2>
          <p class="mt-2 text-sm">Thank you. We will be in touch to book the work.</p>
          <a v-if="quote.data.depositUrl" :href="quote.data.depositUrl" :class="[buttonClass, 'mt-4']" data-testid="quote-pay-deposit">Pay the deposit<AppIcon name="arrow" :size="18" /></a>
        </section>

        <section v-else-if="quote.data.status === 'closed'" :class="card" data-testid="quote-closed">
          <h2 class="text-xl font-black">This quote is closed</h2>
          <p class="mt-2 text-sm">Please call or WhatsApp us from Support and we will send you a new one.</p>
        </section>

        <form v-else :class="card" novalidate data-testid="quote-accept" @submit.prevent="send">
          <h2 class="text-xl font-black">Accept the quote</h2>
          <label class="mt-3 block text-sm font-bold" for="quote-accepted-by">Your full name</label>
          <input id="quote-accepted-by" v-model="acceptedBy" maxlength="140" autocomplete="name" class="mt-1 h-12 w-full rounded-xl border border-primary/20 px-4 text-base" data-testid="quote-name" />
          <p class="mt-2 text-xs text-primary/70">By accepting you agree to the terms above for {{ formatRand(total) }}.</p>
          <p v-if="error" role="alert" class="mt-2 text-sm font-semibold text-red-700" data-testid="quote-error">{{ error }}</p>
          <button type="submit" :class="[buttonClass, 'mt-4']" :disabled="accept.loading" data-testid="quote-accept-button">Accept quote<AppIcon name="arrow" :size="18" /></button>
        </form>
      </template>
    </main>
  </div>
</template>

<style scoped>
.terms :deep(p) { margin-top: 0.25rem; }
</style>
