<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { formatEndsOn, useOffer } from "@/data/useOffer";
import { useResumeOffer } from "@/data/useOfferFlow";
import BrandWave from "@/features/promo/components/BrandWave.vue";
import GoogleRatingLine from "@/features/promo/components/GoogleRatingLine.vue";
import SupportMenu from "@/features/promo/components/SupportMenu.vue";
import { usePhoneScreen } from "@/features/promo/phoneScreen";
import { applyResume, getResumeToken } from "@/features/promo/resume";
import { offerStep, usePromoFlow } from "@/features/promo/usePromoFlow";
import OfferStory from "./OfferStory.vue";
import { isRewardInHeadline } from "./offerText";

// One screen, never scrolled. On a phone a running offer is the full-screen story (spec 049 Decision 15); from md up
// this layout is unchanged. Spacing follows one scale (8, 16, 32, 48): the pill, headline, yellow reward and text
// sit 16 apart, the button is 32 below the text and the info line 8 below the button (owner, 2026-12-02).
const route = useRoute();
const router = useRouter();
const campaign = String(route.params.campaign ?? "");
usePromoFlow().state.campaign = campaign;
const offer = useOffer(campaign, usePromoFlow().state.ref);
const isTermsOpen = ref(false);
// The link in the Area Opened message (spec 061): the person's own details and property fill the flow and it opens at the price
const resumeToken = getResumeToken(route.query);
const resumeFailure = ref("");
const isResuming = ref(!!resumeToken);
async function resume() {
  try {
    applyResume(usePromoFlow().state, (await useResumeOffer().submit({ token: resumeToken }))!);
    router.replace(offerStep("plan"));
  } catch (caught) {
    resumeFailure.value = (caught as { messages?: string[] }).messages?.[0] ?? "This link has expired or was already used. Start again and we will work out your price in a minute.";
    isResuming.value = false;
    router.replace({ query: {} });
  }
}
if (resumeToken) resume();
const isPhone = usePhoneScreen();
const isPublic = computed(() => !!offer.data?.isActive && !offer.data.isMembersOnly);
const hasHero = computed(() => isPublic.value && !!offer.data?.heroImage);
const isRewardShown = computed(() => !!offer.data?.rewardLabel && !isRewardInHeadline(offer.data.headline, offer.data.rewardLabel));
// An address that is not running (unknown, ended, not started, draft) lands on the standard page, like the server does
watch(
  () => offer.data,
  (data) => {
    if (data && !data.isActive && campaign !== "standard") router.replace({ path: `/offer/standard${route.path.slice(route.path.indexOf(campaign) + campaign.length)}`, query: route.query });
  },
);
const buttonClass =
  "flex h-12 w-full max-w-sm items-center justify-center gap-2 rounded-xl bg-accent px-6 text-base font-bold text-primary shadow-md shadow-black/25 focus-visible:ring-4 focus-visible:ring-white/60 focus-visible:outline-none active:scale-[0.98] md:w-auto md:min-w-64";
const pill = "inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-sm font-bold text-accent ring-1 ring-white/15";
const headlineClass = "text-[clamp(2rem,9vw,4.75rem)] leading-[0.95] font-black tracking-tight uppercase md:text-[clamp(2.5rem,6vh,4.75rem)]";
const bodyClass = "max-w-md text-[clamp(1rem,2.4vh,1.125rem)] leading-6 text-white/80";
</script>

<template>
  <div class="relative flex h-dvh flex-col overflow-hidden bg-primary text-white" data-testid="offer">
    <OfferStory v-if="isPhone && isPublic && offer.data && !isResuming && !resumeFailure" :offer="offer.data" :is-reward-shown="isRewardShown" @terms="isTermsOpen = true" />
    <template v-else>
    <header class="safe-top relative z-30 shrink-0">
      <div class="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:h-20 md:px-8">
        <!-- A plain link, not router-link: the app's "/" redirects to /portal, and the way out of an offer is the public landing page -->
        <a href="/" aria-label="Evergro home" data-testid="offer-logo"><BrandLogo on="dark" /></a>
        <SupportMenu dark />
      </div>
    </header>

    <main class="relative z-10 mx-auto flex min-h-0 w-full max-w-6xl flex-1 flex-col justify-center px-4 md:px-8">
      <p v-if="isResuming" class="text-white/70" data-testid="offer-resuming">Getting your price ready…</p>
      <div v-else-if="resumeFailure" class="flex max-w-xl flex-col items-start gap-4" data-testid="offer-resume-failed">
        <h1 :class="headlineClass">This link has ended</h1>
        <p :class="bodyClass">{{ resumeFailure }}</p>
        <router-link :to="`/offer/${campaign}/address`" :class="buttonClass" @click="resumeFailure = ''">Start again<AppIcon name="arrow" :size="18" /></router-link>
      </div>
      <p v-else-if="offer.loading && !offer.data" class="text-white/70">Loading the offer…</p>

      <div v-else-if="isPublic && offer.data" class="grid items-center gap-8 md:grid-cols-2 md:gap-12">
        <div class="flex min-w-0 flex-col items-start gap-4">
          <!-- A friend's link names the friend, not the campaign ("Refer a friend" read as if the visitor should refer) -->
          <p v-if="offer.data.invitedBy" :class="pill" data-testid="offer-invited-by"><AppIcon name="leaf" :size="15" />{{ offer.data.invitedBy }} invited you</p>
          <p v-else :class="pill"><AppIcon name="leaf" :size="15" />{{ offer.data.name }}</p>
          <h1 :class="headlineClass">{{ offer.data.headline }}</h1>
          <p v-if="isRewardShown" class="inline-block rounded-2xl bg-accent px-5 py-2 text-[clamp(1.5rem,6.5vw,2.75rem)] leading-none font-black text-primary" data-testid="offer-reward">{{ offer.data.rewardLabel }}</p>
          <p v-if="offer.data.offerText" :class="[bodyClass, 'line-clamp-3']">{{ offer.data.offerText }}</p>
          <GoogleRatingLine />
          <div class="mt-4 flex w-full flex-col items-stretch gap-2 md:items-start">
            <router-link :to="`/offer/${offer.data.slug}/address`" data-testid="offer-cta" :class="buttonClass">{{ offer.data.callToAction }}<AppIcon name="arrow" :size="18" /></router-link>
            <p class="flex flex-wrap items-center justify-center gap-x-4 text-sm text-white/70 md:justify-start" data-testid="offer-info">
              <button v-if="offer.data.terms" type="button" class="min-h-11 font-bold underline underline-offset-4" data-testid="offer-details-open" @click="isTermsOpen = true">Terms and conditions</button>
              <span>Contact us to stop your plan</span>
              <span v-if="offer.data.endsOn" class="font-bold text-accent">{{ formatEndsOn(offer.data.endsOn) }}</span>
            </p>
          </div>
        </div>

        <!-- A hero image is shown clean: no opacity, tint, gradient or text over it -->
        <img v-if="hasHero" :src="offer.data.heroImage!" alt="" class="hidden max-h-[60dvh] w-full rounded-[2rem] object-cover md:block" data-testid="offer-hero" />
        <!-- With no hero image: a clean brand panel, never the packages. Mowing stripes, because this is a lawn company -->
        <div v-else class="mowing-panel relative hidden aspect-[4/3] max-h-[60dvh] w-full place-items-center rounded-[2rem] md:grid" data-testid="offer-brand-panel" aria-hidden="true">
          <span class="grid size-28 place-items-center rounded-full bg-accent text-primary shadow-xl shadow-black/30"><AppIcon name="leaf" :size="52" /></span>
        </div>
      </div>

      <div v-else-if="offer.data?.isMembersOnly" class="flex max-w-xl flex-col items-start gap-4" data-testid="offer-members-only">
        <p :class="pill"><AppIcon name="leaf" :size="15" />Evergro Landscapers</p>
        <h1 :class="headlineClass">Log in to see this offer</h1>
        <p :class="bodyClass">This offer is for our customers. Log in to your portal and it will be waiting on Home.</p>
        <a href="/login?redirect-to=/portal" data-testid="offer-login" :class="[buttonClass, 'mt-4']">Log in<AppIcon name="arrow" :size="18" /></a>
      </div>

      <div v-else-if="offer.data && !offer.data.isActive && campaign === 'standard'" class="flex max-w-xl flex-col items-start gap-4" data-testid="offer-unavailable">
        <h1 :class="headlineClass">We are updating our prices</h1>
        <p :class="bodyClass">Please call or WhatsApp us from Support and we will help you.</p>
      </div>
    </main>

    <BrandWave class="relative z-0" />
    </template>

    <div v-if="isTermsOpen && offer.data" class="absolute inset-0 z-20 flex items-end bg-black/60 md:items-center md:justify-center" role="dialog" aria-modal="true" aria-label="Terms and conditions" data-testid="offer-details" @click.self="isTermsOpen = false">
      <div class="safe-bottom max-h-[80dvh] w-full overflow-y-auto rounded-t-3xl bg-white p-6 text-primary md:max-w-lg md:rounded-3xl">
        <div class="flex items-start justify-between gap-3">
          <h2 class="text-xl font-black">Terms and conditions</h2>
          <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-primary-soft" aria-label="Close" @click="isTermsOpen = false"><AppIcon name="close" :size="18" /></button>
        </div>
        <p class="mt-1 text-sm font-bold text-primary/70">{{ offer.data.name }}<template v-if="offer.data.endsOn"> · {{ formatEndsOn(offer.data.endsOn) }}</template></p>
        <!-- Cleaned on the server before it is sent -->
        <div class="terms mt-3 text-sm leading-6 text-primary/85" data-testid="offer-terms" v-html="offer.data.terms" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.mowing-panel {
  background: repeating-linear-gradient(90deg, #0f5c3a 0 3.5rem, #0b4a2e 3.5rem 7rem);
  box-shadow: inset 0 0 0 4px rgba(255, 255, 255, 0.12);
}
.terms :deep(h3) { margin-top: 1rem; font-weight: 800; color: var(--color-primary); }
.terms :deep(p) { margin-top: 0.25rem; }
</style>
