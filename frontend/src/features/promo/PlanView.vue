<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { formatRand, getQuoteParams, useOfferQuote } from "@/data/useOfferFlow";
import PlanAddOns from "./components/PlanAddOns.vue";
import PlanFrequencySwitch from "./components/PlanFrequencySwitch.vue";
import PlanPanel from "./components/PlanPanel.vue";
import PlanPills from "./components/PlanPills.vue";
import PlanSummary from "./components/PlanSummary.vue";
import StepShell from "./components/StepShell.vue";
import SupportMenu from "./components/SupportMenu.vue";
import WorkingOut from "./components/WorkingOut.vue";
import { useAcknowledge, withMinimumTime, WORKING_OUT_MS } from "./feedback";
import { findPackageBySlug, getHiddenPackages, getMonthlyTotal, getPlanGroups, getPlanSlug, getStartingAddOns, getStartingPackageId } from "./plan";
import { hasContactDetails, offerStep, usePromoFlow } from "./usePromoFlow";

// The packages priced on the server from what the visitor drew, and the one we recommend with their reasons (specs 025, 026)
const router = useRouter();
const route = useRoute();
const { state } = usePromoFlow();
const campaign = String(route.params.campaign);
const quoteResource = useOfferQuote();
const failure = ref("");
const quote = computed(() => quoteResource.data);
const selected = computed(() => quote.value?.packages.find((item) => item.id === state.packageId));
// The card pays the package and the monthly add-ons, so that is the total shown before signing up (spec 040)
const monthlyTotal = computed(() => (quote.value && selected.value ? getMonthlyTotal(selected.value.perMonth, quote.value.addOns, state.addOns) : null));
const upsell = computed(() => quote.value?.upsells);

const recommendedId = computed(() => quote.value?.recommendation?.packageId ?? null);
const recommended = computed(() => quote.value?.packages.find((item) => item.id === recommendedId.value));
const hiddenPackages = computed(() => getHiddenPackages(quote.value?.packages ?? [], recommendedId.value));
const shownPackages = computed(() => (quote.value?.packages ?? []).filter((item) => !hiddenPackages.value.some((hidden) => hidden.id === item.id)));
// Read against every package in price order, so Premium says "Everything in Standard" even when Standard is hidden
const groups = computed(() => (selected.value ? getPlanGroups(quote.value!.packages, selected.value) : null));
const isRepricing = ref(false);
// The plan shows once the price has been worked out in view and a package is chosen, so nothing changes under the eye
const isReady = ref(false);

// The first price is worked out under the working-out screen, as long as the waitlist's (spec 048 Decision 4)
async function load(minimumMs?: number) {
  await withMinimumTime(quoteResource.submit(getQuoteParams(campaign, state.answers, state.shapes, state.pin!, state.frequency)), minimumMs);
  // The address names the package ("?plan=standard") so a refresh keeps it; without it the earlier choice or the recommended one
  state.packageId = getStartingPackageId(shownPackages.value, recommendedId.value, route.query.plan, state.packageId);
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
    if (state.packageId) router.replace({ query: { ...route.query, plan: getPlanSlug(state.packageId) } });
  } catch (caught) {
    failure.value = (caught as { messages?: string[] }).messages?.[0] ?? "We could not price your lawn. Please try again.";
  }
});

// Weekly or Biweekly: priced again on the spot, the visitor stays on the plan and on the package they chose (spec 060)
async function chooseFrequency(value: "Weekly" | "Fortnightly") {
  if (value === quote.value?.frequency || isRepricing.value) return;
  isRepricing.value = true;
  failure.value = "";
  state.frequency = value;
  try {
    await load();
  } catch (caught) {
    failure.value = (caught as { messages?: string[] }).messages?.[0] ?? "We could not price your lawn. Please try again.";
  } finally {
    isRepricing.value = false;
  }
}

// A pill keeps the address in step with the choice, without a new history entry
watch(
  () => state.packageId,
  (id) => {
    if (isReady.value && id && findPackageBySlug(shownPackages.value, route.query.plan)?.id !== id) router.replace({ query: { ...route.query, plan: getPlanSlug(id) } });
  },
);

const { isAcknowledged, acknowledge } = useAcknowledge();
function next() {
  state.isPriced = quote.value?.outcome === "priced" && !!selected.value && !selected.value.isQuote;
  acknowledge(() => router.push(offerStep("start")));
}
</script>

<template>
  <!-- Working out the price still looks like the step before it; the price itself is a light page like a quote (spec 052) -->
  <StepShell v-if="!quote || !isReady" is-wide :back-to="offerStep('details')">
    <p v-if="failure" role="alert" class="pt-8 text-lg font-bold text-accent" data-testid="offer-plan-error">{{ failure }}</p>
    <div v-else class="mx-auto w-full max-w-md pt-[12dvh] md:mx-0" data-testid="offer-plan-loading"><WorkingOut /></div>
  </StepShell>

  <div v-else class="min-h-dvh bg-stone-50" data-testid="offer-plan">
    <header class="safe-top border-b border-primary/8 bg-white">
      <div class="mx-auto flex h-14 max-w-6xl items-center gap-2 px-4 md:h-20 md:px-8">
        <router-link :to="offerStep('details')" class="-ml-2 grid size-11 shrink-0 place-items-center rounded-full text-primary hover:bg-primary-soft" aria-label="Back"><AppIcon name="back" :size="20" /></router-link>
        <!-- A narrow phone has no room for the wordmark beside Back, Support and Close -->
        <a href="/" aria-label="Evergro home" class="mr-auto"><BrandLogo on="light" icon-only class="sm:hidden" /><BrandLogo on="light" class="hidden sm:inline-flex" /></a>
        <SupportMenu />
        <router-link :to="offerStep()" class="-mr-2 grid size-11 shrink-0 place-items-center rounded-full text-primary hover:bg-primary-soft" aria-label="Close"><AppIcon name="close" :size="20" /></router-link>
      </div>
    </header>

    <div class="mx-auto w-full max-w-6xl px-4 pt-5 pb-40 md:px-8 md:pt-8 md:pb-12">
      <section class="rounded-[2rem] bg-primary p-6 text-white md:p-9">
        <span class="inline-flex items-center gap-2 rounded-full bg-accent px-3.5 py-1.5 text-xs font-extrabold text-primary"><AppIcon name="spark" :size="14" />Your {{ quote.frequency === "Fortnightly" ? "biweekly" : "weekly" }} plan</span>
        <h1 class="mt-4 max-w-xl text-2xl leading-tight font-black tracking-tight md:text-4xl" data-testid="offer-plan-heading">{{ recommended ? `We recommend ${recommended.label}.` : "Pick your package." }}</h1>
        <p class="mt-2 text-sm text-white/70">Priced from what you drew{{ quote.weekday ? `. We work in your area on ${quote.weekday}s` : "" }}.</p>
        <p class="mt-3 flex items-center gap-2 text-sm font-semibold text-white/80"><AppIcon name="pin" :size="16" class="shrink-0 text-accent" />{{ state.street }}, {{ state.suburb }}</p>
      </section>
      <p v-if="failure" role="alert" class="mt-5 text-sm font-bold text-red-700" data-testid="offer-plan-error">{{ failure }}</p>
      <p v-if="quote.outcome === 'quote'" class="mt-5 rounded-3xl border border-primary/10 bg-white p-4 text-primary" data-testid="offer-quote-only">Your lawn needs a quote by hand. Leave your details and we will phone you with a price.</p>

      <div class="mt-6 grid items-start gap-6 md:grid-cols-[minmax(0,1fr)_19rem] lg:grid-cols-[minmax(0,1fr)_22rem] lg:gap-10">
        <div class="min-w-0 space-y-8">
          <PlanFrequencySwitch :model-value="quote.frequency ?? 'Weekly'" :is-busy="isRepricing" @update:model-value="chooseFrequency" />

          <section>
            <PlanPills :packages="shownPackages" :model-value="state.packageId" :recommended-id="recommendedId" @update:model-value="state.packageId = $event" />
            <PlanPanel v-if="selected && groups" class="mt-4" :item="selected" :groups="groups" :is-recommended="selected.id === recommendedId" :reasons="quote.recommendation?.reasons ?? []" :is-busy="isRepricing" />
            <p v-for="hidden in hiddenPackages" :key="hidden.id" class="mt-3 flex items-center gap-2 text-sm text-stone-600" data-testid="offer-package-hidden">
              <AppIcon name="leaf" :size="15" class="shrink-0 text-primary" />Draw your {{ hidden.missing.join(" and ") }} to see {{ hidden.label }}.
            </p>
          </section>

          <section v-if="selected && upsell?.greenCarePerMonth && upsell.greenCarePackages.includes(selected.id)" class="rounded-3xl bg-primary-soft p-4" data-testid="offer-upsell-greencare">
            <p class="font-black text-primary">Add GreenCare for {{ formatRand(upsell.greenCarePerMonth) }} a month</p>
            <p class="mt-1 text-sm text-primary/70">Fertilization and lawn weed control for a thick, green lawn. It comes with Premium.</p>
          </section>
          <PlanAddOns v-model="state.addOns" :add-ons="quote.addOns" />
        </div>

        <PlanSummary :selected="selected" :frequency="quote.frequency ?? 'Weekly'" :add-ons="quote.addOns" :chosen="state.addOns" :deals="quote.deals" :monthly-total="monthlyTotal" :button-label="quote.outcome === 'quote' ? 'Ask for my quote' : 'Continue'" :is-acknowledged="isAcknowledged" @next="next" />
      </div>
    </div>
  </div>
</template>
