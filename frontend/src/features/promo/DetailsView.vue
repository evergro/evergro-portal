<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppDatePicker from "@/components/AppDatePicker.vue";
import AppIcon from "@/components/AppIcon.vue";
import { getLatestBirthday } from "@/data/useProfile";
import { useOfferFlow, useOpenDays, usePaymentChoices, useStartSubscription, useSubmitOfferRequest } from "@/data/useOfferFlow";
import StepAside from "./components/StepAside.vue";
import StepShell from "./components/StepShell.vue";
import PaymentChoiceFields from "./components/PaymentChoiceFields.vue";
import SignUpFields from "./components/SignUpFields.vue";
import StepSpinner from "./components/StepSpinner.vue";
import WorkingOut from "./components/WorkingOut.vue";
import { useAcknowledge, wait, withMinimumTime, ACKNOWLEDGE_MS, WORKING_OUT_MS } from "./feedback";
import { getSignUpError } from "./signUp";
import { getJourneyProgress, getStepBeforeDetails, offerStep, usePromoFlow } from "./usePromoFlow";

// The last step: contact details and consent. A priced plan signs the visitor up here: a password, the first visit day,
// then the account and the subscription in one call and on to the card check (spec 029). A size we quote by hand
// still sends the office a lead with the whole selection (spec 025 Decision 14).
// A pin outside every zone (spec 027) comes here straight from the measure step: no terms and no birthday, because
// nothing is bought, then the working-out moment and the waitlist. The visitor is not told before that moment.
const latestBirthday = getLatestBirthday();
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const submit = useSubmitOfferRequest();
const startSubscription = useStartSubscription();
const openDays = useOpenDays();
const paymentChoices = usePaymentChoices();
// Only in this page's memory: the password is sent once and never stored in the browser (013 Decision 9)
const password = ref("");
const flow = useOfferFlow(campaign);
const offer = computed(() => flow.data?.offer);
const isTermsOpen = ref(false);
const hasAcceptedTerms = ref(false);
const consent = ref(false);
const error = ref("");
const isSending = ref(false);
const isWaitlist = computed(() => state.isWaitlisted);
const isSignUp = computed(() => !isWaitlist.value && state.isPriced);
const isWorkingOut = ref(false);
const { isAcknowledged } = useAcknowledge();
const input = "mt-1.5 h-12 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white focus:border-accent focus:outline-none";
const CONSENT = "I agree that Evergro may contact me about this offer and keep my details for that.";
const fields = [
  { key: "name", label: "Full name", type: "text", auto: "name" },
  { key: "phone", label: "Mobile number", type: "tel", auto: "tel" },
  { key: "email", label: "Email address", type: "email", auto: "email" },
] as const;

onMounted(async () => {
  if (!isSignUp.value || !state.pin) return;
  const days = await openDays.submit({ slug: campaign, latitude: state.pin.lat, longitude: state.pin.lng }).catch(() => []);
  if (!days?.some((day) => day.date === state.startDate)) state.startDate = days?.[0]?.date ?? "";
  // The amounts of each way to pay, from the server's own price path (spec 043); sign-up works them out again
  await paymentChoices.submit({ slug: campaign, selection: getRequest().selection }).catch(() => (state.payment = "service_day"));
});

function getError(): string {
  if (isSignUp.value) {
    const { name, phone, email } = state.details;
    return getSignUpError({ name, phone, email, password: password.value, startDate: state.startDate, consent: consent.value, hasTerms: !!offer.value?.terms, hasAcceptedTerms: hasAcceptedTerms.value });
  }
  if (!consent.value) return "Please tick the box so we may contact you.";
  if (!isWaitlist.value && offer.value?.terms && !hasAcceptedTerms.value) return "Please read and accept the terms and conditions.";
  return "";
}

function getRequest() {
  const birthday = isWaitlist.value ? "" : state.details.birthday;
  return {
    slug: campaign,
    details: JSON.stringify({ ...state.details, birthday, address: state.street, suburb: state.suburb, city: state.city, postal_code: state.postalCode, consent: 1 }),
    selection: JSON.stringify({ answers: state.answers, shapes: state.shapes, pin: state.pin, package: isWaitlist.value ? null : state.packageId, frequency: state.frequency || null, add_ons: isWaitlist.value ? [] : state.addOns, terms_version: offer.value?.termsVersion ?? null, start_date: isSignUp.value ? state.startDate : null, payment: isSignUp.value ? state.payment : null, ref: state.ref || null }),
  };
}

// The new customer is logged in by the answer, so the card page loads fresh with the new session
async function signUp() {
  const request = getRequest();
  const details = { ...JSON.parse(request.details), password: password.value };
  const answer = await startSubscription.submit({ ...request, details: JSON.stringify(details) });
  state.signUp = answer!;
  password.value = "";
  isAcknowledged.value = true;
  await wait(ACKNOWLEDGE_MS);
  window.location.assign(answer!.redirect);
}

async function send() {
  error.value = getError();
  if (error.value) return;
  isSending.value = true;
  isWorkingOut.value = isWaitlist.value;
  try {
    if (isSignUp.value) return await signUp();
    const answer = await withMinimumTime(submit.submit(getRequest()), isWaitlist.value ? WORKING_OUT_MS : undefined);
    if (answer!.outcome === "waitlist") {
      state.waitlistSuburb = answer!.suburb ?? state.suburb;
      return router.push(offerStep("waitlist"));
    }
    isAcknowledged.value = true;
    await wait(ACKNOWLEDGE_MS);
    router.push({ path: offerStep("done"), query: { outcome: answer!.outcome } });
  } catch (failure) {
    isWorkingOut.value = false;
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  } finally {
    isSending.value = false;
  }
}
</script>

<template>
  <StepShell :progress="getJourneyProgress('details', isWorkingOut ? 0.5 : 0)" :back-to="isWorkingOut ? undefined : offerStep(getStepBeforeDetails(isWaitlist))">
    <WorkingOut v-if="isWorkingOut" />
    <form v-else id="details-form" class="flex flex-col" novalidate @submit.prevent="send">
      <h1 class="text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">{{ isSignUp ? "Start your plan" : "Where do we send your offer?" }}</h1>
      <p class="mt-3 flex items-start justify-between gap-3 rounded-2xl bg-white/8 p-4 text-sm text-white/85" data-testid="offer-address-summary">
        <span><span class="block font-bold text-white">Your lawn</span>{{ state.street }}, {{ state.suburb }}, {{ state.city }} {{ state.postalCode }}</span>
        <router-link :to="offerStep('address')" class="shrink-0 font-bold text-accent underline underline-offset-4">Change</router-link>
      </p>
      <label v-for="field in fields" :key="field.key" class="mt-4 block text-sm font-bold">{{ field.label }}
        <input v-model="state.details[field.key]" :type="field.type" :autocomplete="field.auto" :data-testid="`offer-${field.key}`" :class="input" />
      </label>
      <SignUpFields v-if="isSignUp" v-model:password="password" v-model:start-date="state.startDate" :open-days="openDays.data ?? []" :is-loading-days="openDays.loading" :input-class="input" />
      <PaymentChoiceFields v-if="isSignUp && !paymentChoices.error" v-model="state.payment" :choices="paymentChoices.data ?? null" :is-loading="paymentChoices.loading" />
      <!-- The portal's calendar in the offer's dark look, not the browser's own date field (mm/dd/yyyy on many phones) -->
      <div v-if="!isWaitlist" class="mt-4" data-testid="offer-birthday">
        <AppDatePicker id="offer-birthday" v-model="state.details.birthday" dark label="Birthday (optional)" placeholder="Choose your birthday" min="1900-01-01" :max="latestBirthday">
          <template #note>
            <span class="block text-xs font-normal text-white/60">We use only the month, to plan a birthday-month treat for members. Skip it if you prefer.</span>
          </template>
        </AppDatePicker>
      </div>
      <label class="mt-5 flex items-start gap-3 text-sm text-white/85">
        <input v-model="consent" type="checkbox" data-testid="offer-consent" class="mt-1 size-5 shrink-0 accent-[#E5D403]" />{{ CONSENT }}
      </label>
      <label v-if="offer?.terms && !isWaitlist" class="mt-3 flex items-start gap-3 text-sm text-white/85">
        <input v-model="hasAcceptedTerms" type="checkbox" data-testid="offer-accept-terms" class="mt-1 size-5 shrink-0 accent-[#E5D403]" />
        <span>I accept the <button type="button" class="font-bold underline underline-offset-4" data-testid="offer-terms-open" @click.prevent="isTermsOpen = true">terms and conditions</button>.</span>
      </label>
      <p v-if="error" role="alert" class="mt-3 text-sm font-semibold text-accent" data-testid="offer-error">{{ error }}</p>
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
    <template v-if="!isWorkingOut" #footer>
      <button type="submit" form="details-form" data-testid="offer-send" :disabled="isSending" class="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-bold text-primary shadow-md shadow-black/25 active:scale-[0.98] disabled:opacity-80 motion-reduce:active:scale-100" :aria-busy="isSending">
        <template v-if="isAcknowledged">Got it<AppIcon name="check" :size="18" /></template>
        <template v-else-if="isSending"><StepSpinner />{{ isSignUp ? "Starting your plan…" : "Sending…" }}</template>
        <template v-else>{{ isSignUp ? "Start my plan" : "Send" }}<AppIcon name="arrow" :size="18" /></template>
      </button>
    </template>
  </StepShell>
</template>
