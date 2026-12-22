<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow, useOpenDays, usePaymentChoices, useStartSubscription, useSubmitOfferRequest } from "@/data/useOfferFlow";
import PaymentChoiceFields from "./components/PaymentChoiceFields.vue";
import SignUpFields from "./components/SignUpFields.vue";
import StepAside from "./components/StepAside.vue";
import StepShell from "./components/StepShell.vue";
import StepSpinner from "./components/StepSpinner.vue";
import { ACKNOWLEDGE_MS, useAcknowledge, wait } from "./feedback";
import { getStartError } from "./signUp";
import { getOfferRequest, hasContactDetails, offerStep, usePromoFlow } from "./usePromoFlow";

// Start your plan (spec 048 Decision 5): the details the visitor already gave, as a summary with Edit, then only what
// is left: a password, the first visit day, how to pay and the terms. One call makes the account and the subscription
// and goes on to the card or the payment (specs 029, 043). A package we quote by hand asks for the quote here instead.
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const flow = useOfferFlow(campaign);
const offer = computed(() => flow.data?.offer);
const openDays = useOpenDays();
const paymentChoices = usePaymentChoices();
const startSubscription = useStartSubscription();
const submit = useSubmitOfferRequest();
// Only in this page's memory: the password is sent once and never stored in the browser (013 Decision 9)
const password = ref("");
const isTermsOpen = ref(false);
const hasAcceptedTerms = ref(false);
const error = ref("");
const isSending = ref(false);
const isSignUp = computed(() => state.isPriced);
const { isAcknowledged } = useAcknowledge();
const input = "mt-1.5 h-12 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white focus:border-accent focus:outline-none";
const termsVersion = () => offer.value?.termsVersion ?? null;

onMounted(async () => {
  if (!hasContactDetails(state)) return router.replace(offerStep("details"));
  if (state.isWaitlisted || !state.packageId || !state.pin) return router.replace(offerStep("plan"));
  if (!isSignUp.value) return;
  const days = await openDays.submit({ slug: campaign, latitude: state.pin.lat, longitude: state.pin.lng }).catch(() => []);
  if (!days?.some((day) => day.date === state.startDate)) state.startDate = days?.[0]?.date ?? "";
  // The amounts of each way to pay, from the server's own price path (spec 043); sign-up works them out again
  await paymentChoices.submit({ slug: campaign, selection: getOfferRequest(state, campaign, termsVersion(), true).selection }).catch(() => (state.payment = "service_day"));
});

function getError(): string {
  const hasTerms = !!offer.value?.terms;
  if (isSignUp.value) return getStartError({ password: password.value, startDate: state.startDate, hasTerms, hasAcceptedTerms: hasAcceptedTerms.value });
  return hasTerms && !hasAcceptedTerms.value ? "Please read and accept the terms and conditions." : "";
}

// The new customer is logged in by the answer, so the card page loads fresh with the new session
async function signUp() {
  const request = getOfferRequest(state, campaign, termsVersion(), true);
  const details = { ...JSON.parse(request.details), password: password.value };
  const answer = await startSubscription.submit({ ...request, details: JSON.stringify(details) });
  state.signUp = answer!;
  password.value = "";
  isAcknowledged.value = true;
  await wait(ACKNOWLEDGE_MS);
  window.location.assign(answer!.redirect);
}

async function askForQuote() {
  const answer = await submit.submit(getOfferRequest(state, campaign, termsVersion(), false));
  isAcknowledged.value = true;
  await wait(ACKNOWLEDGE_MS);
  router.push({ path: offerStep("done"), query: { outcome: answer!.outcome } });
}

async function send() {
  error.value = getError();
  if (error.value) return;
  isSending.value = true;
  try {
    await (isSignUp.value ? signUp() : askForQuote());
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  } finally {
    isSending.value = false;
  }
}
</script>

<template>
  <StepShell :back-to="offerStep('plan')">
    <form id="start-form" class="flex flex-col" novalidate data-testid="offer-start" @submit.prevent="send">
      <h1 class="text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">{{ isSignUp ? "Start your plan" : "Ask for your quote" }}</h1>
      <section class="mt-4 rounded-2xl bg-white/8 p-4 text-sm text-white/85" data-testid="offer-details-summary" aria-label="Your details">
        <div class="flex items-start justify-between gap-3">
          <p class="min-w-0">
            <span class="block text-base font-extrabold text-white" data-testid="offer-summary-name">{{ state.details.name }}</span>
            <span class="block">{{ state.details.phone }}</span>
            <span class="block break-words">{{ state.details.email }}</span>
            <span class="mt-1 block" data-testid="offer-address-summary">{{ state.street }}, {{ state.suburb }}, {{ state.city }} {{ state.postalCode }}</span>
          </p>
          <router-link :to="{ path: offerStep('details'), query: { then: 'start' } }" class="shrink-0 font-bold text-accent underline underline-offset-4" data-testid="offer-details-edit">Edit</router-link>
        </div>
      </section>
      <template v-if="isSignUp">
        <SignUpFields v-model:password="password" v-model:start-date="state.startDate" :open-days="openDays.data ?? []" :is-loading-days="openDays.loading" :input-class="input" />
        <PaymentChoiceFields v-if="!paymentChoices.error" v-model="state.payment" :choices="paymentChoices.data ?? null" :is-loading="paymentChoices.loading" />
      </template>
      <p v-else class="mt-4 text-white/75">We measure your lawn by hand and phone you with a price.</p>
      <label v-if="offer?.terms" class="mt-5 flex items-start gap-3 text-sm text-white/85">
        <input v-model="hasAcceptedTerms" type="checkbox" data-testid="offer-accept-terms" class="mt-1 size-5 shrink-0 accent-[#E5D403]" />
        <span>I accept the <button type="button" class="font-bold underline underline-offset-4" data-testid="offer-terms-open" @click.prevent="isTermsOpen = true">terms and conditions</button>.</span>
      </label>
    </form>
    <div v-if="isTermsOpen && offer?.terms" class="fixed inset-0 z-50 flex items-end bg-black/60 md:items-center md:justify-center" role="dialog" aria-modal="true" aria-label="Terms and conditions" @click.self="isTermsOpen = false">
      <div class="safe-bottom max-h-[80dvh] w-full overflow-y-auto rounded-t-3xl bg-white p-6 text-primary md:max-w-lg md:rounded-3xl">
        <div class="flex items-start justify-between gap-3">
          <h2 class="text-xl font-black">Terms and conditions</h2>
          <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-primary-soft" aria-label="Close" @click="isTermsOpen = false"><AppIcon name="close" :size="18" /></button>
        </div>
        <div class="mt-3 text-sm leading-6 [&_h3]:mt-4 [&_h3]:font-extrabold [&_p]:mt-1" v-html="offer.terms" />
      </div>
    </div>
    <template #aside><StepAside /></template>
    <template #footer>
      <!-- Beside the button: at the end of the form it sits below the screen, and the button looks dead -->
      <p v-if="error" role="alert" class="mb-3 text-sm font-semibold text-accent" data-testid="offer-error">{{ error }}</p>
      <button type="submit" form="start-form" data-testid="offer-send" :disabled="isSending" class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] disabled:opacity-80 motion-reduce:active:scale-100" :aria-busy="isSending">
        <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
        <template v-else-if="isSending"><StepSpinner />{{ isSignUp ? "Starting your plan…" : "Sending…" }}</template>
        <template v-else>{{ isSignUp ? "Start my plan" : "Ask for my quote" }}<AppIcon name="arrow" :size="18" /></template>
      </button>
    </template>
  </StepShell>
</template>
