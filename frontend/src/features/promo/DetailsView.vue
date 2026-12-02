<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useOfferFlow, useSubmitOfferRequest } from "@/data/useOfferFlow";
import GuideShell from "./components/GuideShell.vue";
import { offerStep, usePromoFlow } from "./usePromoFlow";

// The last step: contact details and consent. The office gets a lead with the whole selection (spec 025 Decision 14).
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const submit = useSubmitOfferRequest();
const flow = useOfferFlow(campaign);
const offer = computed(() => flow.data?.offer);
const isTermsOpen = ref(false);
const hasAcceptedTerms = ref(false);
const consent = ref(false);
const error = ref("");
const CONSENT = "I agree that Evergro may contact me about this offer and keep my details for that.";
const fields = [
  { key: "name", label: "Full name", type: "text", auto: "name" },
  { key: "phone", label: "Mobile number", type: "tel", auto: "tel" },
  { key: "email", label: "Email address", type: "email", auto: "email" },
] as const;

async function send() {
  error.value = "";
  if (!consent.value) {
    error.value = "Please tick the box so we may contact you.";
    return;
  }
  if (offer.value?.terms && !hasAcceptedTerms.value) {
    error.value = "Please read and accept the terms and conditions.";
    return;
  }
  try {
    const answer = await submit.submit({
      slug: campaign,
      details: JSON.stringify({ ...state.details, address: state.street, suburb: state.suburb, city: state.city, postal_code: state.postalCode, consent: 1 }),
      selection: JSON.stringify({ answers: state.answers, shapes: state.shapes, pin: state.pin, package: state.packageId, frequency: state.answers.frequency === "fortnightly" ? "Fortnightly" : "Weekly", add_ons: state.addOns, terms_version: offer.value?.termsVersion ?? null }),
    });
    router.push({ path: offerStep("done"), query: { outcome: answer!.outcome } });
  } catch (failure) {
    error.value = (failure as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.";
  }
}
</script>

<template>
  <GuideShell :step="5" :steps="5" :back-to="offerStep('plan')">
    <form class="flex flex-1 flex-col pt-4" novalidate @submit.prevent="send">
      <h1 class="text-3xl leading-[1.05] font-black tracking-tight uppercase">Where do we send your offer?</h1>
      <p class="mt-3 flex items-start justify-between gap-3 rounded-2xl bg-white/8 p-4 text-sm text-white/85" data-testid="offer-address-summary">
        <span><span class="block font-bold text-white">Your lawn</span>{{ state.street }}, {{ state.suburb }}, {{ state.city }} {{ state.postalCode }}</span>
        <router-link :to="offerStep('address')" class="shrink-0 font-bold text-accent underline underline-offset-4">Change</router-link>
      </p>
      <label v-for="field in fields" :key="field.key" class="mt-4 block text-sm font-bold">{{ field.label }}
        <input v-model="state.details[field.key]" :type="field.type" :autocomplete="field.auto" :data-testid="`offer-${field.key}`" class="mt-1.5 min-h-14 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white focus:border-accent focus:outline-none" />
      </label>
      <label class="mt-4 block text-sm font-bold">Birthday (optional)
        <input v-model="state.details.birthday" type="date" data-testid="offer-birthday" class="mt-1.5 min-h-14 w-full rounded-2xl border border-white/15 bg-white/10 px-4 text-base text-white focus:border-accent focus:outline-none" />
        <span class="mt-1 block text-xs font-normal text-white/60">We use only the month, to plan a birthday-month treat for members. Skip it if you prefer.</span>
      </label>
      <label class="mt-5 flex items-start gap-3 text-sm text-white/85">
        <input v-model="consent" type="checkbox" data-testid="offer-consent" class="mt-1 size-5 shrink-0 accent-[#E5D403]" />{{ CONSENT }}
      </label>
      <label v-if="offer?.terms" class="mt-3 flex items-start gap-3 text-sm text-white/85">
        <input v-model="hasAcceptedTerms" type="checkbox" data-testid="offer-accept-terms" class="mt-1 size-5 shrink-0 accent-[#E5D403]" />
        <span>I accept the <button type="button" class="font-bold underline underline-offset-4" data-testid="offer-terms-open" @click.prevent="isTermsOpen = true">terms and conditions</button>.</span>
      </label>
      <p v-if="error" role="alert" class="mt-3 text-sm font-semibold text-accent" data-testid="offer-error">{{ error }}</p>
      <div class="safe-bottom mt-auto pt-6">
        <button type="submit" data-testid="offer-send" :disabled="submit.loading" class="flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent font-extrabold text-primary shadow-lg shadow-black/20 active:scale-[0.98] disabled:opacity-60">Send<AppIcon name="arrow" :size="18" /></button>
      </div>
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
  </GuideShell>
</template>
