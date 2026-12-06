<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppIcon from "@/components/AppIcon.vue";
import MovingAmount from "@/components/MovingAmount.vue";
import { useStartPropertyPlan } from "@/data/useProperties";
import { formatRand } from "@/data/useOfferFlow";
import type { Property, PropertyOffer } from "@/types";
import { getAddOnPriceText, getPlanFeatures } from "@/features/promo/plan";
import { formatStartDate, getMonthlyTotal, getOnceOffTotal, getPriceCards, type Frequency } from "./price";

// Your price on a property with no plan (spec 028): the packages priced from the drawing staff verified, and Start
// this plan. A property with a plan never shows a price: existing customers keep theirs (Decision 14)
const props = defineProps<{ property: Property; offer: PropertyOffer }>();
const emit = defineEmits<{ started: [property: Property] }>();
const route = useRoute();
const router = useRouter();

const frequency = ref<Frequency>("Weekly");
const cards = computed(() => getPriceCards(props.offer, frequency.value));
// What each package adds to the one below it, read in price order (spec 045)
const features = computed(() => {
  const list = frequency.value === "Weekly" ? props.offer.packages : props.offer.fortnightlyPackages;
  return Object.fromEntries(list.map((item) => [item.id, getPlanFeatures(list, item)]));
});
const packageId = ref(props.offer.recommendationId ?? "");
const chosen = computed(() => cards.value.find((item) => item.id === packageId.value));
const addOns = ref<string[]>([]);
const startDate = ref(props.offer.startDates[0] ?? "");
const total = computed(() => getMonthlyTotal(props.offer, chosen.value, addOns.value));
const onceOff = computed(() => getOnceOffTotal(props.offer, addOns.value));
// The card page sends the customer back here with ?start=1, so the sheet opens again
const isSheetOpen = ref(route.query.start === "1");
const start = useStartPropertyPlan();
const error = computed(() => (start.error ? "We couldn’t start the plan. Please try again or contact us." : ""));

watch(cards, (list) => {
  if (!list.some((item) => item.id === packageId.value && !item.isQuote)) packageId.value = list.find((item) => !item.isQuote)?.id ?? "";
});

const toggle = (id: string) => (addOns.value = addOns.value.includes(id) ? addOns.value.filter((item) => item !== id) : [...addOns.value, id]);

function openSheet(id: string) {
  packageId.value = id;
  isSheetOpen.value = true;
}

function addCard() {
  router.push({ path: "/portal/account/payments/card", query: { return: `${route.path}?start=1` } });
}

async function confirm() {
  const property = await start.submit({ property_id: props.property.id, package: packageId.value, frequency: frequency.value, add_ons: addOns.value, start_date: startDate.value });
  isSheetOpen.value = false;
  emit("started", property as Property);
}
</script>

<template>
  <div data-testid="property-price">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 id="price-heading" class="text-base font-extrabold text-primary lg:text-lg">Your price</h2>
        <p class="mt-0.5 text-sm text-primary/65">From the drawing we checked. No VAT is added.</p>
      </div>
      <div class="flex rounded-2xl bg-primary-soft p-1 text-sm font-bold" role="radiogroup" aria-label="How often">
        <button v-for="option in (['Weekly', 'Fortnightly'] as const)" :key="option" type="button" role="radio" :aria-checked="frequency === option" class="min-h-10 rounded-xl px-3" :class="frequency === option ? 'bg-white text-primary shadow-sm' : 'text-primary/60'" :data-testid="`price-frequency-${option}`" @click="frequency = option">
          {{ option === "Weekly" ? "Every week" : "Every 2 weeks" }}
        </button>
      </div>
    </div>

    <!-- One card for each package: the name, then the price and the button, then what it does or adds (spec 045) -->
    <ul class="mt-4 grid gap-3">
      <li v-for="item in cards" :key="item.id" data-testid="price-package" class="rounded-2xl border p-4" :class="item.id === offer.recommendationId ? 'border-primary bg-primary text-white' : 'border-primary/10 bg-white text-primary'">
        <div class="sm:flex sm:items-center sm:justify-between sm:gap-6">
          <div>
            <p v-if="item.id === offer.recommendationId" class="mb-2 inline-flex w-fit items-center gap-1 rounded-full bg-accent px-2.5 py-0.5 text-xs font-extrabold text-primary"><AppIcon name="star" :size="12" />Recommended</p>
            <p class="text-lg font-black">{{ item.name }}</p>
            <p class="mt-1 font-black tracking-tight" data-testid="price-package-amount">
              <template v-if="item.perMonth != null"><span class="text-3xl"><MovingAmount :amount="item.perMonth" :on-dark="item.id === offer.recommendationId" /></span><span class="text-sm font-bold opacity-60"> /month</span></template>
              <span v-else class="text-base">We confirm the price</span>
            </p>
          </div>
          <button v-if="!item.isQuote" type="button" class="mt-3 min-h-11 w-full rounded-xl px-5 text-sm font-bold whitespace-nowrap sm:mt-0 sm:w-auto" :class="item.id === offer.recommendationId ? 'bg-accent text-primary' : 'bg-primary-soft text-primary'" :data-testid="`price-start-${item.id}`" @click="openSheet(item.id)">Start this plan</button>
        </div>
        <div class="mt-4 space-y-2 border-t pt-4" :class="item.id === offer.recommendationId ? 'border-white/15' : 'border-primary/10'" data-testid="price-package-features">
          <p v-if="features[item.id]?.basedOn" class="text-sm font-black">Everything in {{ features[item.id].basedOn }}, plus:</p>
          <p v-for="line in features[item.id]?.items" :key="line" class="flex items-start gap-2 text-sm"><AppIcon name="check" :size="14" class="mt-0.5 shrink-0" />{{ line }}</p>
        </div>
      </li>
    </ul>

    <!-- The sheet: a bottom sheet on a phone, a dialog on a laptop -->
    <div v-if="isSheetOpen" class="fixed inset-0 z-50 flex items-end justify-center bg-primary/40 backdrop-blur-sm sm:items-center sm:p-5" @click.self="isSheetOpen = false">
      <section class="max-h-[92dvh] w-full max-w-md overflow-y-auto rounded-t-3xl bg-white p-6 shadow-2xl sm:rounded-3xl" role="dialog" aria-modal="true" aria-labelledby="start-heading" data-testid="start-plan-sheet">
        <div class="flex items-start justify-between gap-3">
          <h2 id="start-heading" class="text-xl font-extrabold text-primary">Start your plan</h2>
          <button type="button" class="-m-2 grid size-11 place-items-center rounded-xl text-primary/60 hover:bg-primary-soft" aria-label="Close" @click="isSheetOpen = false"><span aria-hidden="true" class="text-2xl leading-none">×</span></button>
        </div>
        <p class="mt-1 text-sm text-primary/65">{{ chosen?.name }}, {{ frequency === "Weekly" ? "every week" : "every 2 weeks" }}</p>

        <fieldset v-if="offer.addOns.length" class="mt-5">
          <legend class="text-sm font-extrabold text-primary">Add-ons</legend>
          <button v-for="addOn in offer.addOns" :key="addOn.id" type="button" role="checkbox" :aria-checked="addOns.includes(addOn.id)" class="mt-2 flex min-h-12 w-full items-center gap-3 rounded-2xl border px-4 py-2 text-left" :class="addOns.includes(addOn.id) ? 'border-primary bg-primary-soft' : 'border-primary/10'" :data-testid="`start-addon-${addOn.id}`" @click="toggle(addOn.id)">
            <span class="grid size-6 shrink-0 place-items-center rounded-full border-2" :class="addOns.includes(addOn.id) ? 'border-primary bg-primary text-accent' : 'border-primary/25'"><AppIcon v-if="addOns.includes(addOn.id)" name="check" :size="12" /></span>
            <span class="min-w-0 flex-1"><span class="block text-sm font-bold text-primary">{{ addOn.name }}</span><span class="block text-sm text-primary/65" data-testid="start-addon-price">{{ getAddOnPriceText(addOn) }}</span></span>
          </button>
        </fieldset>

        <fieldset v-if="offer.startDates.length" class="mt-5">
          <legend class="text-sm font-extrabold text-primary">First visit</legend>
          <div class="mt-2 grid grid-cols-2 gap-2">
            <label v-for="day in offer.startDates" :key="day" class="flex min-h-12 cursor-pointer items-center justify-center rounded-2xl border px-3 text-center text-sm font-bold" :class="startDate === day ? 'border-primary bg-primary text-white' : 'border-primary/10 text-primary'">
              <input v-model="startDate" type="radio" name="start-date" :value="day" class="sr-only" :data-testid="`start-date-${day}`" />{{ formatStartDate(day) }}
            </label>
          </div>
          <p class="mt-2 text-xs leading-5 text-primary/60">Your first invoice is made on this day and paid with your card.</p>
        </fieldset>
        <p v-else class="mt-5 text-sm leading-6 text-primary/70">We don’t have a visit day for this area yet. <router-link to="/portal/support" class="font-bold text-primary underline">Contact us</router-link> to start.</p>

        <p class="mt-5 flex items-baseline justify-between border-t border-primary/10 pt-4 font-black text-primary">
          <span>Each month</span><span class="text-2xl" data-testid="start-plan-total"><MovingAmount v-if="total != null" :amount="total" /></span>
        </p>
        <p v-if="onceOff" class="mt-1 flex items-baseline justify-between text-sm font-bold text-primary/70" data-testid="start-plan-once-off">
          <span>Once-off on your first visit</span><MovingAmount :amount="onceOff" />
        </p>
        <p v-if="error" class="mt-3 text-sm font-semibold text-red-700" role="alert">{{ error }}</p>
        <div class="mt-5">
          <AppButton v-if="!offer.hasCard" data-testid="start-plan-card" @click="addCard">Add a card first</AppButton>
          <AppButton v-else :disabled="start.loading || !startDate || !chosen" data-testid="start-plan-confirm" @click="confirm">Start on {{ startDate ? formatStartDate(startDate) : "…" }}</AppButton>
        </div>
      </section>
    </div>
  </div>
</template>
