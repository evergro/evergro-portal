<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { formatEndsOn, useOffer } from "@/data/useOffer";
import BrandWave from "@/features/promo/components/BrandWave.vue";
import SupportMenu from "@/features/promo/components/SupportMenu.vue";
import { usePromoFlow } from "@/features/promo/usePromoFlow";

// One screen, never scrolled. Spacing follows one scale (8, 16, 32, 48): the pill, headline, yellow reward and text
// sit 16 apart, the button is 32 below the text and the info line 8 below the button (owner, 2026-12-02).
const route = useRoute();
const router = useRouter();
const campaign = String(route.params.campaign ?? "");
usePromoFlow().state.campaign = campaign;
const offer = useOffer(campaign);
const isTermsOpen = ref(false);
const isPublic = computed(() => !!offer.data?.isActive && !offer.data.isMembersOnly);
const hasHero = computed(() => isPublic.value && !!offer.data?.heroImage);
// An address that is not running (unknown, ended, not started, draft) lands on the standard page, like the server does
watch(
  () => offer.data,
  (data) => {
    if (data && !data.isActive && campaign !== "standard") router.replace(`/offer/standard${route.path.slice(route.path.indexOf(campaign) + campaign.length)}`);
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
    <header class="safe-top relative z-10 shrink-0">
      <div class="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:h-20 md:px-8">
        <router-link to="/" aria-label="Evergro home"><BrandLogo on="dark" /></router-link>
        <SupportMenu dark />
      </div>
    </header>

    <main class="relative z-10 mx-auto flex min-h-0 w-full max-w-6xl flex-1 flex-col justify-center px-4 md:px-8">
      <p v-if="offer.loading && !offer.data" class="text-white/70">Loading the offer…</p>

      <div v-else-if="isPublic && offer.data" class="grid items-center gap-8 md:gap-12" :class="hasHero || !offer.data.packages?.length ? 'md:grid-cols-2' : 'md:grid-cols-[1.1fr_0.9fr]'">
        <div class="flex min-w-0 flex-col items-start gap-4">
          <img v-if="hasHero" :src="offer.data.heroImage!" alt="" class="h-[13dvh] w-full rounded-2xl object-[50%_30%] object-cover md:hidden" data-testid="offer-hero-mobile" />
          <p :class="pill"><AppIcon name="leaf" :size="15" />{{ offer.data.name }}</p>
          <h1 :class="headlineClass">{{ offer.data.headline }}</h1>
          <p v-if="offer.data.rewardLabel" class="inline-block rounded-2xl bg-accent px-5 py-2 text-[clamp(1.5rem,6.5vw,2.75rem)] leading-none font-black text-primary" data-testid="offer-reward">{{ offer.data.rewardLabel }}</p>
          <p v-if="offer.data.offerText" :class="[bodyClass, 'line-clamp-3']">{{ offer.data.offerText }}</p>
          <ul v-if="hasHero && offer.data.packages?.length" class="flex flex-wrap gap-2" aria-label="Packages" data-testid="offer-package-chips">
            <li v-for="item in offer.data.packages" :key="item.name" class="rounded-full bg-white/10 px-3 py-1 text-sm font-bold ring-1 ring-white/15">{{ item.name }}</li>
          </ul>
          <ul v-else-if="offer.data.packages?.length" class="flex flex-wrap gap-2 md:hidden" aria-label="Packages">
            <li v-for="item in offer.data.packages" :key="item.name" class="rounded-full bg-white/10 px-3 py-1 text-sm font-bold ring-1 ring-white/15">{{ item.name }}</li>
          </ul>
          <div class="mt-4 flex w-full flex-col items-stretch gap-2 md:items-start">
            <router-link :to="`/offer/${offer.data.slug}/address`" data-testid="offer-cta" :class="buttonClass">{{ offer.data.callToAction }}<AppIcon name="arrow" :size="18" /></router-link>
            <p class="flex flex-wrap items-center justify-center gap-x-4 text-sm text-white/70 md:justify-start" data-testid="offer-info">
              <button v-if="offer.data.terms" type="button" class="min-h-11 font-bold underline underline-offset-4" data-testid="offer-details-open" @click="isTermsOpen = true">Terms and conditions</button>
              <span>No contract, cancel any time</span>
              <span v-if="offer.data.endsOn" class="font-bold text-accent">{{ formatEndsOn(offer.data.endsOn) }}</span>
            </p>
          </div>
        </div>

        <!-- A hero image is shown clean: no opacity, tint, gradient or text over it -->
        <img v-if="hasHero" :src="offer.data.heroImage!" alt="" class="hidden max-h-[60dvh] w-full rounded-[2rem] object-cover md:block" data-testid="offer-hero" />
        <div v-else-if="offer.data.packages?.length" class="hidden md:block" data-testid="offer-packages">
          <div class="rounded-[2.5rem] rounded-tl-[6rem] border-4 border-white/15 bg-white/[0.06] p-8 shadow-2xl shadow-black/30">
            <p class="text-lg font-black text-accent">Pick the care that fits your lawn</p>
            <ol class="mt-4 space-y-3">
              <li v-for="(item, index) in offer.data.packages" :key="item.name" class="rounded-2xl bg-primary/70 p-4 ring-1 ring-white/10">
                <div class="flex items-center gap-3">
                  <span class="h-2 rounded-full bg-accent" :style="{ width: `${2.5 + index * 1.75}rem` }" aria-hidden="true" />
                  <h2 class="text-xl font-black">{{ item.name }}</h2>
                </div>
                <p class="mt-1.5 text-sm leading-5 text-white/75">{{ item.summary }}</p>
              </li>
            </ol>
          </div>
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
.terms :deep(h3) { margin-top: 1rem; font-weight: 800; color: var(--color-primary); }
.terms :deep(p) { margin-top: 0.25rem; }
</style>
