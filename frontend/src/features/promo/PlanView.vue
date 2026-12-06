<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import { formatRand, getQuoteParams, useOfferQuote } from "@/data/useOfferFlow";
import StepShell from "./components/StepShell.vue";
import StepSpinner from "./components/StepSpinner.vue";
import WorkingOut from "./components/WorkingOut.vue";
import { useAcknowledge, withMinimumTime, WORKING_OUT_MS } from "./feedback";
import type { OfferAddOn } from "@/types";
import { getAddOnPriceText, getPlanFeatures, getStartingAddOns, getHiddenPackages, getMeasuredText, getMonthlyTotal, getPhoneOrder, isAddOnChoosable, isDealLost, PHONE_HEADING_ORDER } from "./plan";
import { hasContactDetails, offerStep, usePromoFlow } from "./usePromoFlow";

// The packages priced on the server from what the visitor drew, and the one we recommend with their reasons (specs 025, 026)
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const quoteResource = useOfferQuote();
const failure = ref("");
const quote = computed(() => quoteResource.data);
const selected = computed(() => quote.value?.packages.find((item) => item.id === state.packageId));
// The card cost alone hides the add-ons, so the visitor sees what the card pays before signing up (spec 040)
const monthlyTotal = computed(() => (quote.value && selected.value ? getMonthlyTotal(selected.value.perMonth, quote.value.addOns, state.addOns) : null));
const hasAddOnsInTotal = computed(() => monthlyTotal.value != null && monthlyTotal.value !== selected.value?.perMonth);
const upsell = computed(() => quote.value?.upsells);

const recommendedId = computed(() => quote.value?.recommendation?.packageId ?? null);
const recommended = computed(() => quote.value?.packages.find((item) => item.id === recommendedId.value));
const hiddenPackages = computed(() => getHiddenPackages(quote.value?.packages ?? [], recommendedId.value));
const shownPackages = computed(() => (quote.value?.packages ?? []).filter((item) => !hiddenPackages.value.some((hidden) => hidden.id === item.id)));
// Read against every package in price order, so Premium says "Everything in Standard" even when Standard is hidden
const features = computed(() => Object.fromEntries((quote.value?.packages ?? []).map((item) => [item.id, getPlanFeatures(quote.value!.packages, item)])));
const phoneOrder = computed(() => getPhoneOrder(shownPackages.value, recommendedId.value));
const isRepricing = ref(false);
// The plan shows once the price has been worked out in view and a package is chosen, so nothing changes under the eye
const isReady = ref(false);

// The first price is worked out under the working-out screen, as long as the waitlist's (spec 048 Decision 4)
async function load(minimumMs?: number) {
  await withMinimumTime(quoteResource.submit(getQuoteParams(campaign, state.answers, state.shapes, state.pin!, state.frequency)), minimumMs);
  const ids = shownPackages.value.map((item) => item.id);
  if (!ids.includes(state.packageId)) state.packageId = recommendedId.value ?? ids[0] ?? "";
}

onMounted(async () => {
  if (!state.pin || !state.shapes.length) return router.replace(offerStep("measure"));
  if (state.isWaitlisted || !hasContactDetails(state)) return router.replace(offerStep("details"));
  try {
    await load(WORKING_OUT_MS);
    // A zone changed since the measure step: no price for this pin, so back to the details to join the waitlist (spec 027)
    if (quote.value!.outcome === "waitlist") {
      state.isWaitlisted = true;
      return router.replace(offerStep("details"));
    }
    state.addOns = getStartingAddOns(quote.value!.addOns, state.addOns);
    isReady.value = true;
  } catch (caught) {
    failure.value = (caught as { messages?: string[] }).messages?.[0] ?? "We could not price your lawn. Please try again.";
  }
});

// Every week instead: priced again on the spot, the visitor stays on the plan (spec 026 Decision 9)
async function chooseWeekly() {
  isRepricing.value = true;
  state.frequency = "Weekly";
  try {
    await load();
  } catch (caught) {
    failure.value = (caught as { messages?: string[] }).messages?.[0] ?? "We could not price your lawn. Please try again.";
  } finally {
    isRepricing.value = false;
  }
}

const toggle = (addOn: OfferAddOn) => {
  if (!isAddOnChoosable(addOn)) return;
  state.addOns = state.addOns.includes(addOn.id) ? state.addOns.filter((item) => item !== addOn.id) : [...state.addOns, addOn.id];
};
const { isAcknowledged, acknowledge } = useAcknowledge();
function next() {
  state.isPriced = quote.value?.outcome === "priced" && !!selected.value && !selected.value.isQuote;
  acknowledge(() => router.push(offerStep("start")));
}
</script>

<template>
  <StepShell is-wide :back-to="offerStep('details')">
    <p v-if="failure" role="alert" class="pt-8 text-lg font-bold text-accent" data-testid="offer-plan-error">{{ failure }}</p>
    <div v-else-if="!quote || !isReady" class="mx-auto w-full max-w-md pt-[12dvh] md:mx-0" data-testid="offer-plan-loading"><WorkingOut /></div>

    <div v-else data-testid="offer-plan">
      <div class="max-w-xl pt-2">
        <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Your {{ quote.frequency === "Fortnightly" ? "fortnightly" : "weekly" }} plan</p>
        <h1 class="mt-2 text-[clamp(2rem,5dvh,3rem)] leading-[1] font-black tracking-tight" data-testid="offer-plan-heading">{{ recommended ? `We recommend ${recommended.name}.` : "Pick your package." }}</h1>
        <p class="mt-3 text-white/65">Priced from what you drew{{ quote.weekday ? `. We work in your area on ${quote.weekday}s` : "" }}. Prices are in rand. No VAT is added.</p>
      </div>
      <p v-if="quote.outcome === 'quote'" class="mt-6 rounded-2xl bg-white/10 p-4 text-white/85" data-testid="offer-quote-only">Your lawn needs a quote by hand. Leave your details and we will phone you with a price.</p>

      <div class="mt-7 grid grid-cols-2 gap-3 md:items-stretch md:gap-4" :class="shownPackages.length === 2 ? 'md:grid-cols-2' : 'md:grid-cols-3'" role="radiogroup" aria-label="Packages">
        <p v-if="recommended && shownPackages.length > 1" class="col-span-2 mt-3 text-xs font-extrabold tracking-[0.16em] text-white/60 uppercase [order:var(--phone-order)] md:hidden" :style="{ '--phone-order': PHONE_HEADING_ORDER }">Other packages</p>
        <button
          v-for="item in shownPackages"
          :key="item.id"
          type="button"
          role="radio"
          :aria-checked="state.packageId === item.id"
          :data-testid="`offer-package-${item.id}`"
          :data-recommended="item.id === recommendedId || undefined"
          class="relative flex flex-col rounded-3xl border text-left transition [order:var(--phone-order)] active:scale-[0.99] motion-reduce:active:scale-100 md:[order:0]"
          :class="[
            item.id === recommendedId ? 'col-span-2 p-5 md:col-span-1' : 'p-4 md:p-5',
            state.packageId === item.id ? 'border-accent bg-white text-primary ring-2 ring-accent' : item.id === recommendedId ? 'border-accent/70 bg-white/10 hover:bg-white/14' : 'border-white/15 bg-white/7 hover:bg-white/12',
          ]"
          :style="{ '--phone-order': phoneOrder[item.id] }"
          @click="state.packageId = item.id"
        >
          <span v-if="item.id === recommendedId" class="absolute -top-3 left-5 rounded-full bg-accent px-3 py-1 text-xs font-extrabold text-primary shadow" data-testid="offer-recommended-badge">Recommended for you</span>
          <span class="block font-black" :class="item.id === recommendedId ? 'text-2xl' : 'text-lg md:text-xl'">{{ item.name }}</span>
          <span v-if="item.perMonth != null" class="mt-3 block font-black tracking-tight" :class="item.id === recommendedId ? 'text-4xl' : 'text-2xl md:text-4xl'" data-testid="offer-package-price"><MovingAmount :amount="item.perMonth" :on-dark="state.packageId !== item.id" /><span class="text-sm font-bold" :class="state.packageId === item.id ? 'text-primary/45' : 'text-white/50'"> /month</span></span>
          <span v-else class="mt-3 block text-lg font-black md:text-xl">We quote this one</span>
          <span class="mt-1 text-xs font-bold" :class="[state.packageId === item.id ? 'text-primary/60' : 'text-white/60', item.id === recommendedId ? 'block' : 'hidden md:block']" data-testid="offer-package-measured">{{ getMeasuredText(item) }}</span>
          <span class="mt-4 space-y-2 border-t pt-4" :class="[state.packageId === item.id ? 'border-primary/10' : 'border-white/12', item.id === recommendedId ? 'block' : 'hidden md:block']" data-testid="offer-package-features">
            <span v-if="features[item.id].basedOn" class="block text-sm font-black">Everything in {{ features[item.id].basedOn }}, plus:</span>
            <span v-for="line in features[item.id].items" :key="line" class="flex items-start gap-2 text-sm"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0" />{{ line }}</span>
          </span>
          <span v-if="item.id === recommendedId && quote.recommendation?.reasons.length" class="mt-4 block rounded-2xl p-3" :class="state.packageId === item.id ? 'bg-primary-soft' : 'bg-white/8'" data-testid="offer-reasons">
            <span class="flex items-center gap-2 text-sm font-black" :class="state.packageId === item.id ? 'text-primary' : 'text-accent'"><AppIcon name="spark" :size="14" />Why we recommend it</span>
            <span v-for="reason in quote.recommendation.reasons" :key="reason" class="mt-1.5 flex gap-2 text-sm leading-5"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0" />{{ reason }}</span>
          </span>
        </button>
      </div>
      <p v-for="hidden in hiddenPackages" :key="hidden.id" class="mt-3 flex items-center gap-2 text-sm text-white/70" data-testid="offer-package-hidden">
        <AppIcon name="leaf" :size="15" class="shrink-0 text-accent" />Draw your {{ hidden.missing.join(" and ") }} to see {{ hidden.name }}.
      </p>

      <section v-if="quote.deals.length" class="mt-6 grid gap-3 md:grid-cols-2" data-testid="offer-deals">
        <template v-for="deal in quote.deals" :key="deal.label">
          <p v-if="isDealLost(deal, quote.addOns, state.addOns)" class="rounded-2xl border border-white/15 bg-white/7 p-4 text-sm text-white/80" data-testid="offer-deal-lost">
            <span class="block font-black text-white line-through decoration-2">{{ deal.label }}</span>
            <span class="mt-1 block">Your first cut is not free because you chose a clean-up first.</span>
          </p>
          <p v-else class="flex items-center gap-3 rounded-2xl bg-accent p-4 font-black text-primary"><AppIcon name="spark" :size="18" />{{ deal.label }}</p>
        </template>
      </section>

      <section v-if="selected && upsell?.greenCarePerMonth && upsell.greenCarePackages.includes(selected.id)" class="mt-6 rounded-2xl border border-white/15 bg-white/7 p-4" data-testid="offer-upsell-greencare">
        <p class="font-black">Add GreenCare for {{ formatRand(upsell.greenCarePerMonth) }} a month</p>
        <p class="mt-1 text-sm text-white/70">Fertiliser and aeration for a thick, green lawn. It comes with Premium.</p>
      </section>
      <section v-if="quote.frequency === 'Fortnightly' && selected && upsell?.weeklyPerMonth[selected.id]" class="mt-3 flex flex-col gap-3 rounded-2xl border border-white/15 bg-white/7 p-4 md:flex-row md:items-center" data-testid="offer-upsell-weekly">
        <span class="flex-1">
          <span class="block font-black">Every week for {{ formatRand(upsell.weeklyPerMonth[selected.id]) }} a month</span>
          <span class="mt-1 block text-sm text-white/70">Weekly cuts keep grass short and strong.</span>
        </span>
        <button type="button" class="flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl border border-accent px-5 font-bold text-accent hover:bg-accent/10 disabled:opacity-70" :disabled="isRepricing" data-testid="offer-weekly-instead" @click="chooseWeekly"><StepSpinner v-if="isRepricing" />Every week instead</button>
      </section>

      <section v-if="quote.addOns.length" class="mt-8">
        <h2 class="text-xl font-black">Add-ons</h2>
        <div class="mt-3 grid gap-3 md:grid-cols-2">
          <button v-for="addOn in quote.addOns" :key="addOn.id" type="button" role="checkbox" :aria-checked="state.addOns.includes(addOn.id)" :aria-disabled="!isAddOnChoosable(addOn) || undefined" :data-testid="`offer-addon-${addOn.id}`" class="flex min-h-16 items-center gap-3 rounded-2xl border px-4 py-3 text-left" :class="[state.addOns.includes(addOn.id) ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7', !isAddOnChoosable(addOn) && 'cursor-default']" @click="toggle(addOn)">
            <span class="min-w-0 flex-1"><span class="block font-extrabold">{{ addOn.name }}</span><span class="block text-sm opacity-70" data-testid="offer-addon-price">{{ getAddOnPriceText(addOn) }}</span><span v-if="addOn.isRequired" class="mt-0.5 block text-sm font-bold" data-testid="offer-addon-required">Needed first: your lawn has not been cut in a while</span></span>
            <span v-if="addOn.isRequired" class="grid size-7 shrink-0 place-items-center rounded-full bg-primary text-accent" aria-hidden="true"><AppIcon name="lock" :size="14" /></span>
            <span v-else-if="isAddOnChoosable(addOn)" class="grid size-7 shrink-0 place-items-center rounded-full border-2" :class="state.addOns.includes(addOn.id) ? 'border-primary bg-primary text-accent' : 'border-white/30'"><AppIcon v-if="state.addOns.includes(addOn.id)" name="check" :size="14" /></span>
          </button>
        </div>
      </section>

    </div>
    <template v-if="quote && isReady" #footer>
      <p v-if="hasAddOnsInTotal" class="mb-2 text-center text-sm font-bold text-white/80" data-testid="offer-plan-total"><MovingAmount :amount="monthlyTotal!" on-dark /> a month with your add-ons</p>
      <button type="button" data-testid="offer-plan-next" class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] motion-reduce:active:scale-100" @click="next">
        <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
        <template v-else>{{ quote.outcome === "quote" ? "Ask for my quote" : "Continue" }}<AppIcon name="arrow" :size="18" /></template>
      </button>
    </template>
  </StepShell>
</template>
