<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { getPhoneLink, getWhatsappLink, usePublicSupport } from "@/data/useSupport";
import StepShell from "./components/StepShell.vue";
import { formatRand } from "@/data/useOfferFlow";
import { formatVisitDay, getSuccessLines } from "./signUp";
import { getPaidLines } from "./paymentChoice";
import { getJourneyProgress, usePromoFlow } from "./usePromoFlow";

const route = useRoute();
const { state, reset } = usePromoFlow();
// After a sign-up and the card page (spec 029): what the server made, the first visit and what happens next
const signUp = computed(() => (outcome.value === "signed-up" ? state.signUp : null));
// Paying now (spec 043) has its own lines: what was paid, or that the invoice waits, and when the next one comes
const isPaid = computed(() => route.query.paid === "1");
const isPayingNow = computed(() => !!signUp.value && (signUp.value.payment ?? "service_day") !== "service_day");
const successLines = computed(() => {
  if (!signUp.value) return [];
  return isPayingNow.value ? getPaidLines(signUp.value, isPaid.value) : getSuccessLines(signUp.value, route.query.card === "saved");
});
function goToPortal() {
  reset();
  window.location.assign("/portal");
}
const support = usePublicSupport();
const outcome = computed(() => String(route.query.outcome ?? "priced"));
const message = computed(
  () =>
    ({
      quote: ["We will send your quote soon.", "We will measure your lawn by hand and phone you with a price."],
      priced: ["Thanks! We have your offer.", "A team member will phone you to confirm your plan and your first visit."],
    })[outcome.value] ?? ["Thanks!", "We will be in touch."],
);
</script>

<template>
  <StepShell is-wide :progress="getJourneyProgress('done')" has-no-close>
    <div v-if="signUp" class="mx-auto max-w-md py-4" data-testid="offer-success">
      <span class="mx-auto grid size-16 place-items-center rounded-full bg-accent text-primary"><AppIcon name="check" :size="30" /></span>
      <h1 class="mt-6 text-center text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">Welcome to Evergro!</h1>
      <div class="mt-6 grid grid-cols-2 gap-3 text-primary">
        <p class="rounded-2xl bg-white p-4"><span class="block text-xs font-extrabold tracking-[0.12em] text-primary/50 uppercase">First visit</span><span class="mt-1 block text-lg leading-6 font-black" data-testid="offer-success-day">{{ formatVisitDay(signUp.firstVisit) }}</span></p>
        <p class="rounded-2xl bg-white p-4"><template v-if="isPayingNow && isPaid"><span class="block text-xs font-extrabold tracking-[0.12em] text-primary/50 uppercase">Paid today</span><span class="mt-1 block text-lg leading-6 font-black" data-testid="offer-success-price">{{ formatRand(signUp.amountNow) }} for a {{ signUp.payment === "year" ? "year" : "month" }}</span></template><template v-else><span class="block text-xs font-extrabold tracking-[0.12em] text-primary/50 uppercase">{{ signUp.packageName }}</span><span class="mt-1 block text-lg leading-6 font-black" data-testid="offer-success-price">{{ formatRand(signUp.perMonth) }} a month</span></template></p>
      </div>
      <h2 class="mt-6 font-black">What happens next</h2>
      <ol class="mt-2 space-y-2">
        <li v-for="(line, index) in successLines" :key="line" class="flex gap-3 text-sm leading-6 text-white/85"><span class="grid size-6 shrink-0 place-items-center rounded-full bg-white/12 text-xs font-black">{{ index + 1 }}</span>{{ line }}</li>
      </ol>
      <button type="button" class="mt-8 flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary" data-testid="offer-success-portal" @click="goToPortal">Go to my portal<AppIcon name="arrow" :size="18" /></button>
    </div>
    <div v-else class="mx-auto max-w-md py-4 text-center" data-testid="offer-done">
      <span class="mx-auto grid size-16 place-items-center rounded-full bg-accent text-primary"><AppIcon name="check" :size="30" /></span>
      <h1 class="mt-6 text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">{{ message[0] }}</h1>
      <p class="mx-auto mt-3 max-w-sm leading-6 text-white/75">{{ message[1] }}</p>
      <div class="mt-8 space-y-3">
        <a v-if="support.phone" :href="getPhoneLink(support.phone)" class="flex h-12 items-center justify-center gap-3 rounded-xl bg-accent font-bold text-primary"><AppIcon name="phone" />Call us</a>
        <a v-if="support.whatsapp" :href="getWhatsappLink(support.whatsapp)" target="_blank" rel="noopener" class="flex h-12 items-center justify-center gap-3 rounded-xl border border-white/25 font-bold"><AppIcon name="message" />WhatsApp us</a>
        <router-link to="/" class="block pt-2 text-center text-sm font-bold underline underline-offset-4" @click="reset()">Back to the start</router-link>
      </div>
    </div>
  </StepShell>
</template>
