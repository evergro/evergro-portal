<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute } from "vue-router";
import AsyncState from "@/components/AsyncState.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { getErrorMessage, useQuote } from "@/data/useQuote";
import SupportMenu from "@/features/promo/components/SupportMenu.vue";
import type { QuoteAcceptance } from "@/types";
import DeclineSheet from "./DeclineSheet.vue";
import PaySheet from "./PaySheet.vue";
import QuoteHero from "./QuoteHero.vue";
import QuoteLines from "./QuoteLines.vue";
import QuoteOutcome from "./QuoteOutcome.vue";
import QuotePlanPicker from "./QuotePlanPicker.vue";
import { getQuoteForChoice, getRecommendedChoice, getShownQuote, getTotals, type Payment } from "./quoteTotals";
import QuoteSummary from "./QuoteSummary.vue";

// One page for a guest with the link from the email (/quote/<name>?key=) and for the customer inside the portal
// (/portal/quotes/<name>), as the checkout is (spec 050)
const route = useRoute();
const inPortal = !route.meta.bare;
const name = String(route.params.name ?? "");
const key = inPortal ? null : String(route.query.key ?? "");
const { quote, accept, pay, decline, reopen } = useQuote(name, key);

const added = ref<string[]>([]);
const sheet = ref<"" | "pay" | "decline">("");
const error = ref("");
const result = ref<QuoteAcceptance | null>(null);
// A quote with plan options opens on the recommended one; the customer's pick changes every line and total shown
const picked = ref<string | null>(null);
const choice = computed(() => picked.value ?? (quote.data ? getRecommendedChoice(quote.data.choices) : null));
const priced = computed(() => (quote.data ? getQuoteForChoice(quote.data, choice.value) : null));
const shown = computed(() => (priced.value ? getShownQuote(priced.value, result.value, added.value) : null));
const totals = computed(() => (shown.value ? getTotals(shown.value, added.value) : null));
const busy = computed(() => accept.resource.loading || pay.resource.loading || decline.resource.loading || reopen.resource.loading);
watch(sheet, () => (error.value = ""));

async function run(action: () => Promise<void>) {
  error.value = "";
  try {
    await action();
  } catch (failure) {
    error.value = getErrorMessage(failure);
  }
}

const sendAccept = (values: { accepted_by: string; payment: Payment }) =>
  run(async () => {
    result.value = await accept.send({ ...values, optional_lines: JSON.stringify(added.value), terms_version: quote.data?.termsVersion ?? "", choices: JSON.stringify(quote.data?.choices.length && choice.value ? [choice.value] : []) });
    sheet.value = "";
    // Straight on to the checkout, which offers the saved card
    if (result.value.url) window.location.assign(result.value.url);
    else await quote.reload();
  });

const sendPayment = () => run(async () => window.location.assign((await pay.send()).url));

const sendDecline = (values: { reason: string; note: string }) =>
  run(async () => {
    quote.setData(await decline.send(values));
    sheet.value = "";
    window.scrollTo({ top: 0 });
  });

const sendReopen = () => run(async () => quote.setData(await reopen.send()));
</script>

<template>
  <div :class="inPortal ? '' : 'min-h-dvh bg-stone-50'" data-testid="quote-page">
    <header v-if="!inPortal" class="safe-top border-b border-primary/8 bg-white">
      <div class="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:h-20 md:px-8">
        <a href="/" aria-label="Evergro home"><BrandLogo on="light" /></a>
        <SupportMenu />
      </div>
    </header>

    <div class="mx-auto w-full max-w-6xl px-4 pt-5 md:px-8 md:pt-8" :class="shown?.status === 'open' ? 'pb-40 md:pb-12' : 'pb-12'">
      <div v-if="quote.error && !inPortal" class="py-10" data-testid="quote-invalid">
        <h1 class="text-2xl font-black text-primary">This link is not valid</h1>
        <p class="mt-2 text-stone-600">It may have expired, or it was copied only in part. Please call or WhatsApp us from Support and we will send you a new one.</p>
      </div>
      <AsyncState v-else-if="!quote.data" :resource="quote" />

      <template v-else-if="shown && totals">
        <QuoteHero :quote="shown" />
        <QuoteOutcome class="mt-5" :quote="shown" :result="result" :busy="busy" :error="error" :in-portal="inPortal" @reopen="sendReopen" @pay="sendPayment" />
        <div class="mt-6 grid items-start gap-6 md:grid-cols-[1fr_20rem] lg:grid-cols-[1fr_24rem] lg:gap-10">
          <div class="min-w-0 space-y-6">
            <QuotePlanPicker v-if="shown.status === 'open' && quote.data.choices.length && choice" :model-value="choice" @update:model-value="picked = $event" :choices="quote.data.choices" />
            <QuoteLines v-model="added" :quote="shown" />
          </div>
          <QuoteSummary :quote="shown" :totals="totals" :in-portal="inPortal" @accept="sheet = 'pay'" @decline="sheet = 'decline'" />
        </div>
        <PaySheet v-if="sheet === 'pay'" :quote="shown" :total="totals.total" :busy="busy" :error="error" @close="sheet = ''" @accept="sendAccept" />
        <DeclineSheet v-if="sheet === 'decline'" :busy="busy" :error="error" @close="sheet = ''" @decline="sendDecline" />
      </template>
    </div>
  </div>
</template>
