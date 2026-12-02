<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import GuideShell from "./components/GuideShell.vue";
import { offerStep, usePromoFlow } from "./usePromoFlow";

const router = useRouter();
const { state } = usePromoFlow();
const error = ref("");

function next() {
  if (!state.street.trim() || !state.suburb.trim() || !state.city.trim()) {
    error.value = "Add your street address, suburb and city so we can find your lawn.";
    return;
  }
  if (!/^\d{4}$/.test(state.postalCode.trim())) {
    error.value = "Enter your 4 digit postal code, like 2196.";
    return;
  }
  router.push(offerStep("questions"));
}
</script>

<template>
  <GuideShell :step="1" :steps="5" :back-to="offerStep()">
    <form class="flex flex-1 flex-col pt-4" novalidate @submit.prevent="next">
      <h1 class="text-3xl leading-[1.1] font-black tracking-tight">Where is your lawn?</h1>
      <p class="mt-2 text-white/65">We use it to find your property on the map and check that we work in your area.</p>
      <label class="mt-6 block text-sm font-bold">Street address
        <input v-model="state.street" data-testid="offer-street" autocomplete="address-line1" class="mt-1.5 min-h-14 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white placeholder:text-white/40 focus:border-accent focus:outline-none" placeholder="12 Acacia Road" />
      </label>
      <label class="mt-4 block text-sm font-bold">Suburb
        <input v-model="state.suburb" data-testid="offer-suburb" autocomplete="address-level2" class="mt-1.5 min-h-14 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white placeholder:text-white/40 focus:border-accent focus:outline-none" placeholder="Rosebank" />
      </label>
      <div class="mt-4 grid grid-cols-[1fr_8.5rem] gap-3">
        <label class="block text-sm font-bold">City
          <input v-model="state.city" data-testid="offer-city" autocomplete="address-level1" class="mt-1.5 min-h-14 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white placeholder:text-white/40 focus:border-accent focus:outline-none" placeholder="Johannesburg" />
        </label>
        <label class="block text-sm font-bold">Postal code
          <input v-model="state.postalCode" data-testid="offer-postal-code" inputmode="numeric" maxlength="4" autocomplete="postal-code" class="mt-1.5 min-h-14 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white placeholder:text-white/40 focus:border-accent focus:outline-none" placeholder="2196" />
        </label>
      </div>
      <p v-if="error" role="alert" class="mt-3 text-sm font-semibold text-accent">{{ error }}</p>
      <div class="safe-bottom mt-auto pt-6">
        <button type="submit" data-testid="offer-address-next" class="flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent font-extrabold text-primary shadow-lg shadow-black/20 active:scale-[0.98]">Continue<AppIcon name="arrow" :size="18" /></button>
      </div>
    </form>
  </GuideShell>
</template>
