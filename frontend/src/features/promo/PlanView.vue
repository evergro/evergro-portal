<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { formatRand, getQuoteParams, useOfferQuote } from "@/data/useOfferFlow";
import StepShell from "./components/StepShell.vue";
import StepSpinner from "./components/StepSpinner.vue";
import { useAcknowledge, withMinimumTime } from "./feedback";
import { getJourneyProgress, offerStep, usePromoFlow } from "./usePromoFlow";

// Three packages priced on the server from the measured areas and this campaign's answers (spec 025)
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const quoteResource = useOfferQuote();
const failure = ref("");
const quote = computed(() => quoteResource.data);
const selected = computed(() => quote.value?.packages.find((item) => item.id === state.packageId));
const upsell = computed(() => quote.value?.upsells);

onMounted(async () => {
  if (!state.pin || !state.shapes.length) return router.replace(offerStep("measure"));
  try {
    await withMinimumTime(quoteResource.submit(getQuoteParams(campaign, state.answers, state.shapes, state.pin)));
    const ids = quote.value!.packages.map((item) => item.id);
    if (!ids.includes(state.packageId)) state.packageId = quote.value!.recommendation?.packageId ?? ids[0] ?? "";
    state.addOns = state.addOns.length ? state.addOns : quote.value!.addOns.filter((item) => item.isSuggested).map((item) => item.id);
  } catch (caught) {
    failure.value = (caught as { messages?: string[] }).messages?.[0] ?? "We could not price your lawn. Please try again.";
  }
});

const toggle = (id: string) => (state.addOns = state.addOns.includes(id) ? state.addOns.filter((item) => item !== id) : [...state.addOns, id]);
const priceText = (price: number | null) => (price == null ? "We confirm the price" : `${formatRand(price)} a month`);
const { isAcknowledged, acknowledge } = useAcknowledge();
const next = () => acknowledge(() => router.push(offerStep("details")));
</script>

<template>
  <StepShell is-wide :progress="getJourneyProgress('plan')" :back-to="offerStep('measure')">
    <p v-if="failure" role="alert" class="pt-8 text-lg font-bold text-accent" data-testid="offer-plan-error">{{ failure }}</p>
    <p v-else-if="!quote" class="flex items-center gap-3 pt-8 text-lg font-bold text-white" data-testid="offer-plan-loading" role="status"><StepSpinner />Working out your price…</p>

    <div v-else-if="quote.outcome === 'waitlist'" class="max-w-xl pt-6" data-testid="offer-waitlist">
      <h1 class="text-3xl font-black tracking-tight uppercase">We do not work in your area yet</h1>
      <p class="mt-3 text-white/70">Leave your details and we will tell you the day we start near you.</p>
      <button type="button" class="mt-6 flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent px-8 font-bold text-primary md:w-auto" @click="next">Join the waitlist<AppIcon name="arrow" :size="18" /></button>
    </div>

    <div v-else data-testid="offer-plan">
      <div class="max-w-xl pt-2">
        <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Your {{ quote.frequency?.toLowerCase() }} offer</p>
        <h1 class="mt-2 text-4xl leading-[1] font-black tracking-tight uppercase md:text-5xl">Pick your package.</h1>
        <p class="mt-3 text-white/65">Priced from the size of your lawn{{ quote.weekday ? `. We work in your area on ${quote.weekday}s` : "" }}. Prices are in rand. No VAT is added.</p>
      </div>
      <section v-if="quote.recommendation?.reasons.length" class="mt-6 max-w-2xl rounded-2xl bg-white/8 p-4" data-testid="offer-reasons">
        <p class="flex items-center gap-2 font-black text-accent"><AppIcon name="spark" :size="16" />Why we suggest this</p>
        <ul class="mt-2 space-y-1.5 text-sm leading-6 text-white/85">
          <li v-for="reason in quote.recommendation.reasons" :key="reason" class="flex gap-2"><AppIcon name="check" :size="14" class="mt-1.5 shrink-0 text-accent" />{{ reason }}</li>
        </ul>
      </section>
      <p v-if="quote.outcome === 'quote'" class="mt-6 rounded-2xl bg-white/10 p-4 text-white/85" data-testid="offer-quote-only">Your lawn needs a quote by hand. Leave your details and we will phone you with a price.</p>

      <div class="mt-6 grid gap-4 md:grid-cols-3 md:items-stretch" role="radiogroup" aria-label="Packages">
        <button
          v-for="item in quote.packages"
          :key="item.id"
          type="button"
          role="radio"
          :aria-checked="state.packageId === item.id"
          :data-testid="`offer-package-${item.id}`"
          class="relative flex flex-col rounded-3xl border p-5 text-left transition active:scale-[0.99]"
          :class="state.packageId === item.id ? 'border-accent bg-white text-primary ring-2 ring-accent' : 'border-white/15 bg-white/7 hover:bg-white/12'"
          @click="state.packageId = item.id"
        >
          <span v-if="item.id === quote.recommendation?.packageId" class="absolute -top-3 left-5 rounded-full bg-accent px-3 py-1 text-xs font-extrabold text-primary shadow">Recommended for you</span>
          <span class="block text-xl font-black">{{ item.name }}</span>
          <span class="block text-sm" :class="state.packageId === item.id ? 'text-stone-500' : 'text-white/55'">{{ item.tagline }}</span>
          <span v-if="item.perMonth != null" class="mt-5 block text-4xl font-black tracking-tight" data-testid="offer-package-price">{{ formatRand(item.perMonth) }}<span class="text-sm font-bold" :class="state.packageId === item.id ? 'text-primary/45' : 'text-white/50'"> /month</span></span>
          <span v-else class="mt-5 block text-xl font-black">We quote this one</span>
          <span class="mt-1 block text-sm font-bold" :class="state.packageId === item.id ? 'text-primary/60' : 'text-white/60'">{{ item.visitsPerMonth }} visits a month<template v-if="item.perVisit != null"> · {{ formatRand(item.perVisit) }} a visit</template></span>
          <span v-for="line in item.measures.filter((row) => row.area === 0 && row.measure !== 'Lawn')" :key="line.measure" class="mt-2 block text-xs font-bold text-amber-500" data-testid="offer-not-measured">Not drawn: {{ line.label.toLowerCase() }}, so the price may rise</span>
          <span class="mt-4 block space-y-2 border-t pt-4" :class="state.packageId === item.id ? 'border-primary/10' : 'border-white/12'">
            <span v-for="line in item.includes" :key="line" class="flex items-start gap-2 text-sm"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0" />{{ line }}</span>
          </span>
        </button>
      </div>

      <section v-if="quote.deals.length" class="mt-6 grid gap-3 md:grid-cols-2" data-testid="offer-deals">
        <p v-for="deal in quote.deals" :key="deal.label" class="flex items-center gap-3 rounded-2xl bg-accent p-4 font-black text-primary"><AppIcon name="spark" :size="18" />{{ deal.label }}</p>
      </section>

      <section v-if="selected && upsell?.greenCarePerMonth && upsell.greenCarePackages.includes(selected.id)" class="mt-6 rounded-2xl border border-white/15 bg-white/7 p-4" data-testid="offer-upsell-greencare">
        <p class="font-black">Add GreenCare for {{ formatRand(upsell.greenCarePerMonth) }} a month</p>
        <p class="mt-1 text-sm text-white/70">Fertiliser and aeration for a thick, green lawn. It comes with Premium.</p>
      </section>
      <section v-if="selected && upsell?.weeklyPerMonth[selected.id]" class="mt-3 rounded-2xl border border-white/15 bg-white/7 p-4" data-testid="offer-upsell-weekly">
        <p class="font-black">Every week for {{ formatRand(upsell.weeklyPerMonth[selected.id]) }} a month</p>
        <p class="mt-1 text-sm text-white/70">Weekly cuts keep grass short and strong. Choose weekly on the questions screen.</p>
      </section>

      <section v-if="quote.addOns.length" class="mt-8">
        <h2 class="text-xl font-black">Add-ons</h2>
        <div class="mt-3 grid gap-3 md:grid-cols-2">
          <button v-for="addOn in quote.addOns" :key="addOn.id" type="button" role="checkbox" :aria-checked="state.addOns.includes(addOn.id)" :data-testid="`offer-addon-${addOn.id}`" class="flex min-h-16 items-center gap-3 rounded-2xl border px-4 py-3 text-left" :class="state.addOns.includes(addOn.id) ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7'" @click="toggle(addOn.id)">
            <span class="min-w-0 flex-1"><span class="block font-extrabold">{{ addOn.name }}</span><span class="block text-sm opacity-70">{{ addOn.ratePerSquareMetre ? `${formatRand(addOn.ratePerSquareMetre)} per m²` : priceText(addOn.perMonth) }}</span></span>
            <span class="grid size-7 shrink-0 place-items-center rounded-full border-2" :class="state.addOns.includes(addOn.id) ? 'border-primary bg-primary text-accent' : 'border-white/30'"><AppIcon v-if="state.addOns.includes(addOn.id)" name="check" :size="14" /></span>
          </button>
        </div>
      </section>

    </div>
    <template v-if="quote && quote.outcome !== 'waitlist'" #footer>
      <button type="button" data-testid="offer-plan-next" class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] motion-reduce:active:scale-100" @click="next">
        <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
        <template v-else>{{ quote.outcome === "quote" ? "Ask for my quote" : "Continue" }}<AppIcon name="arrow" :size="18" /></template>
      </button>
    </template>
  </StepShell>
</template>
