<script setup lang="ts">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useSubmitOfferRequest } from "@/data/useOfferFlow";
import GuideShell from "./components/GuideShell.vue";
import { offerStep, usePromoFlow } from "./usePromoFlow";

// The last step: contact details and consent. The office gets a lead with the whole selection (spec 025 Decision 14).
const router = useRouter();
const { state } = usePromoFlow();
const campaign = String(useRoute().params.campaign);
const submit = useSubmitOfferRequest();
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
  try {
    const answer = await submit.submit({
      slug: campaign,
      details: JSON.stringify({ ...state.details, address: state.street, suburb: state.suburb, consent: 1 }),
      selection: JSON.stringify({ answers: state.answers, shapes: state.shapes, pin: state.pin, package: state.packageId, frequency: state.answers.frequency === "fortnightly" ? "Fortnightly" : "Weekly", add_ons: state.addOns }),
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
      <p v-if="error" role="alert" class="mt-3 text-sm font-semibold text-accent" data-testid="offer-error">{{ error }}</p>
      <div class="safe-bottom mt-auto pt-6">
        <button type="submit" data-testid="offer-send" :disabled="submit.loading" class="flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent font-extrabold text-primary shadow-lg shadow-black/20 active:scale-[0.98] disabled:opacity-60">Send<AppIcon name="arrow" :size="18" /></button>
      </div>
    </form>
  </GuideShell>
</template>
