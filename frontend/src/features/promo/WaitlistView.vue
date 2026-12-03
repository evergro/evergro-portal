<script setup lang="ts">
import { computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import GoogleRatingLine from "./components/GoogleRatingLine.vue";
import StepShell from "./components/StepShell.vue";
import SupportMenu from "./components/SupportMenu.vue";
import { getJourneyProgress, offerStep, usePromoFlow } from "./usePromoFlow";
import { shareWithNeighbour } from "./waitlist";

// After the working-out moment, for a pin outside every zone: a warm no, and the waitlist (spec 027 Decision 3).
// No price, no terms and no packages.
const router = useRouter();
const { state, reset } = usePromoFlow();
const suburb = computed(() => state.waitlistSuburb || state.suburb);
const firstName = computed(() => state.details.name.trim().split(/\s+/)[0] ?? "");
const offerLink = computed(() => `${window.location.origin}${offerStep()}`);

onMounted(() => {
  if (!state.waitlistSuburb) router.replace(offerStep());
});

function backToOffer() {
  const link = offerStep();
  reset();
  router.push(link);
}
</script>

<template>
  <StepShell is-wide :progress="getJourneyProgress('done')" has-no-close>
    <template #actions><SupportMenu dark /></template>
    <div class="mx-auto max-w-lg py-4" data-testid="offer-waitlist">
      <span class="grid size-16 place-items-center rounded-full bg-accent text-primary"><AppIcon name="pin" :size="28" /></span>
      <h1 class="mt-6 text-[clamp(1.75rem,4.6dvh,2.5rem)] leading-[1.05] font-black tracking-tight" data-testid="offer-waitlist-heading">We're not in {{ suburb }} yet.</h1>
      <p class="mt-4 text-lg leading-7 text-white/80" data-testid="offer-waitlist-text">
        Thank you<template v-if="firstName">, {{ firstName }}</template>. Our crews don't work in your area yet, so we can't give you a price today. You're on our waitlist, and we'll contact you as soon as we start near you. We open a new area when enough neighbours join, so sharing helps.
      </p>
      <GoogleRatingLine class="mt-3" />
      <div class="mt-8 grid gap-3 md:grid-cols-2">
        <button type="button" class="flex h-12 items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary active:scale-[0.98] motion-reduce:active:scale-100" data-testid="offer-waitlist-share" @click="shareWithNeighbour(offerLink)"><AppIcon name="message" :size="18" />Share with a neighbour</button>
        <button type="button" class="flex h-12 items-center justify-center gap-2 rounded-xl border border-white/25 font-bold hover:bg-white/10" data-testid="offer-waitlist-back" @click="backToOffer">Back to the offer</button>
      </div>
    </div>
  </StepShell>
</template>
