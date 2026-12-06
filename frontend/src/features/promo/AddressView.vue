<script setup lang="ts">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow } from "@/data/useOfferFlow";
import { useAcknowledge } from "./feedback";
import type { FoundAddress } from "@/services/measure/address";
import StepAside from "./components/StepAside.vue";
import StepShell from "./components/StepShell.vue";
import StreetAddressInput from "./components/StreetAddressInput.vue";
import { getJourneyProgress, offerStep, usePromoFlow } from "./usePromoFlow";
import { useQuestionCount } from "./useQuestionCount";

const router = useRouter();
const { state } = usePromoFlow();
useQuestionCount(useOfferFlow(String(useRoute().params.campaign)));
const error = ref("");
const { isAcknowledged, acknowledge } = useAcknowledge();
const input = "mt-1.5 h-12 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white placeholder:text-white/40 focus:border-accent focus:outline-none";

// A picked place fills every field and, before any lawn is drawn, places the measure step's pin (spec 047 Decision 6)
function fill({ location, ...address }: FoundAddress) {
  Object.assign(state, address);
  if (!state.shapes.length) state.pin = location;
  error.value = "";
}

// Typing after a pick means another address: the measure step finds the typed one instead
function forgetPickedPin() {
  if (!state.shapes.length) state.pin = null;
}

function next() {
  if (!state.street.trim() || !state.suburb.trim() || !state.city.trim()) {
    error.value = "Add your street address, suburb and city so we can find your lawn.";
    return;
  }
  if (!/^\d{4}$/.test(state.postalCode.trim())) {
    error.value = "Enter your 4 digit postal code, like 1449.";
    return;
  }
  error.value = "";
  acknowledge(() => router.push(offerStep("questions")));
}
</script>

<template>
  <StepShell :progress="getJourneyProgress('address', state.questionCount)" :back-to="offerStep()">
    <form id="address-form" class="flex flex-col gap-4" novalidate @submit.prevent="next">
      <div>
        <h1 class="text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">Where is your lawn?</h1>
        <p class="mt-2 text-white/70">We use it to find your property on the map and check that we work in your area.</p>
      </div>
      <div class="text-sm font-bold">
        <label for="offer-street" class="block">Street address</label>
        <StreetAddressInput v-model="state.street" :input-class="input" @picked="fill" @typed="forgetPickedPin" />
      </div>
      <label class="block text-sm font-bold">Suburb
        <input v-model="state.suburb" data-testid="offer-suburb" autocomplete="address-level2" :class="input" placeholder="Sky City" />
      </label>
      <div class="grid grid-cols-[1fr_8.5rem] gap-3">
        <label class="block text-sm font-bold">City
          <input v-model="state.city" data-testid="offer-city" autocomplete="address-level1" :class="input" placeholder="Alberton" />
        </label>
        <label class="block text-sm font-bold">Postal code
          <input v-model="state.postalCode" data-testid="offer-postal-code" inputmode="numeric" maxlength="4" autocomplete="postal-code" :class="input" placeholder="1449" />
        </label>
      </div>
      <p v-if="error" role="alert" class="text-sm font-semibold text-accent">{{ error }}</p>
    </form>
    <template #aside><StepAside /></template>
    <template #footer>
      <button type="submit" form="address-form" data-testid="offer-address-next" class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] motion-reduce:active:scale-100">
        <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
        <template v-else>Continue<AppIcon name="arrow" :size="18" /></template>
      </button>
    </template>
  </StepShell>
</template>
