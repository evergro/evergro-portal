<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow, useSubmitOfferRequest } from "@/data/useOfferFlow";
import StepAside from "./components/StepAside.vue";
import StepShell from "./components/StepShell.vue";
import StepSpinner from "./components/StepSpinner.vue";
import WorkingOut from "./components/WorkingOut.vue";
import { useAcknowledge, withMinimumTime, WORKING_OUT_MS } from "./feedback";
import { getContactError } from "./signUp";
import { getJourneyProgress, getOfferRequest, offerStep, usePromoFlow } from "./usePromoFlow";
import { useQuestionCount } from "./useQuestionCount";

// Who to send the price to, before the price (spec 048 Decision 4): the same short form for everyone, so a visitor
// outside our zones is not told before the working-out moment. Outside the zones the waitlist request goes now and the
// working-out screen shows here; a served visitor goes on to the plan, which works the price out under the same screen.
// From Edit on Start your plan (?then=start) the visitor goes straight back there.
const router = useRouter();
const route = useRoute();
const { state } = usePromoFlow();
const campaign = String(route.params.campaign);
const flow = useOfferFlow(campaign);
useQuestionCount(flow);
const submit = useSubmitOfferRequest();
const error = ref("");
const isWorkingOut = ref(false);
const isReturningToStart = computed(() => route.query.then === "start" && !!state.packageId && !state.isWaitlisted);
const { isAcknowledged, acknowledge } = useAcknowledge();
// No bar once the price is being worked out, or on an Edit from after the price (spec 052)
const progress = computed(() => (isWorkingOut.value || route.query.then === "start" ? undefined : getJourneyProgress("details", state.questionCount)));
const input = "mt-1.5 h-12 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white focus:border-accent focus:outline-none";
const CONSENT = "I agree that Evergro may contact me about this offer and keep my details for that.";
const fields = [
  { key: "name", label: "Full name", type: "text", auto: "name" },
  { key: "phone", label: "Mobile number", type: "tel", auto: "tel" },
  { key: "email", label: "Email address", type: "email", auto: "email" },
] as const;

async function joinWaitlist() {
  isWorkingOut.value = true;
  try {
    const answer = await withMinimumTime(submit.submit(getOfferRequest(state, campaign, flow.data?.offer.termsVersion ?? null, false)), WORKING_OUT_MS);
    state.waitlistSuburb = answer!.suburb ?? state.suburb;
    router.push(offerStep(answer!.outcome === "waitlist" ? "waitlist" : "plan"));
  } catch (failure) {
    isWorkingOut.value = false;
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}

function next() {
  error.value = getContactError({ ...state.details, consent: state.consent });
  if (error.value) return;
  if (state.isWaitlisted) return joinWaitlist();
  acknowledge(() => router.push(offerStep(isReturningToStart.value ? "start" : "plan")));
}
</script>

<template>
  <StepShell :progress="progress" :back-to="isWorkingOut ? undefined : offerStep(isReturningToStart ? 'start' : 'measure')">
    <WorkingOut v-if="isWorkingOut" />
    <form v-else id="details-form" class="flex flex-col" novalidate data-testid="offer-details-form" @submit.prevent="next">
      <h1 class="text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">Where do we send your price?</h1>
      <p class="mt-2 text-white/70">We work it out on the next screen and keep it for you.</p>
      <p class="mt-3 flex items-start justify-between gap-3 rounded-2xl bg-white/8 p-4 text-sm text-white/85" data-testid="offer-address-summary">
        <span><span class="block font-bold text-white">Your lawn</span>{{ state.street }}, {{ state.suburb }}, {{ state.city }} {{ state.postalCode }}</span>
        <router-link :to="offerStep('address')" class="shrink-0 font-bold text-accent underline underline-offset-4">Change</router-link>
      </p>
      <label v-for="field in fields" :key="field.key" class="mt-4 block text-sm font-bold">{{ field.label }}
        <input v-model="state.details[field.key]" :type="field.type" :autocomplete="field.auto" :data-testid="`offer-${field.key}`" :class="input" />
      </label>
      <label class="mt-5 flex items-start gap-3 text-sm text-white/85">
        <input v-model="state.consent" type="checkbox" data-testid="offer-consent" class="mt-1 size-5 shrink-0 accent-[#E5D403]" />{{ CONSENT }}
      </label>
    </form>
    <template #aside><StepAside /></template>
    <template v-if="!isWorkingOut" #footer>
      <!-- Beside the button: at the end of the form it sits below the screen, and the button looks dead -->
      <p v-if="error" role="alert" class="mb-3 text-sm font-semibold text-accent" data-testid="offer-error">{{ error }}</p>
      <button type="submit" form="details-form" data-testid="offer-send" :disabled="submit.loading" class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] disabled:opacity-80 motion-reduce:active:scale-100">
        <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
        <template v-else-if="submit.loading"><StepSpinner />Sending…</template>
        <template v-else>{{ isReturningToStart ? "Save" : "See my price" }}<AppIcon name="arrow" :size="18" /></template>
      </button>
    </template>
  </StepShell>
</template>
