<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import BrandLogo from "@/components/BrandLogo.vue";
import { formatEndsOn, useOffer } from "@/data/useOffer";
import { usePublicSupport } from "@/data/useSupport";
import { usePromoFlow } from "@/features/promo/usePromoFlow";

// One screen, never scrolled: header, headline, a short line and the button pinned at the bottom (owner, 2026-12-02).
// The details sit behind a link, so nothing is below the fold.
const route = useRoute();
const campaign = String(route.params.campaign ?? "");
usePromoFlow().state.campaign = campaign;
const offer = useOffer(campaign);
const support = usePublicSupport();
const isDetailsOpen = ref(false);
const isPublic = computed(() => !!offer.data?.isActive && !offer.data.isMembersOnly);
// The page never scrolls, so the document takes no scrollbar either
// and the page behind it takes the brand colour, so no white strip shows where a scrollbar would be
onMounted(() => Object.assign(document.documentElement.style, { overflow: "hidden", background: "var(--color-primary)", scrollbarGutter: "auto" }));
onBeforeUnmount(() => Object.assign(document.documentElement.style, { overflow: "", background: "", scrollbarGutter: "" }));
const buttonClass =
  "flex h-12 w-full max-w-sm items-center justify-center gap-2 rounded-xl bg-accent px-6 text-base font-bold text-primary shadow-md shadow-black/25 focus-visible:ring-4 focus-visible:ring-white/60 focus-visible:outline-none active:scale-[0.98] md:w-auto md:min-w-64";
</script>

<template>
  <div class="relative flex h-dvh flex-col overflow-hidden bg-primary text-white" data-testid="offer">
    <svg class="pointer-events-none absolute -right-48 -bottom-24 w-[46rem] max-w-none opacity-50 md:-right-24 md:-bottom-12 md:opacity-80" viewBox="0 0 700 300" fill="none" aria-hidden="true">
      <path d="M0 220C150 150 300 290 480 190S650 120 700 150" stroke="#E5D403" stroke-width="10" stroke-linecap="round" />
    </svg>

    <header class="safe-top relative z-10 shrink-0">
      <div class="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:h-20 md:px-8">
        <router-link to="/" aria-label="Evergro home"><BrandLogo on="dark" /></router-link>
        <a v-if="support.phone" data-testid="promo-call" :href="`tel:${support.phone.replace(/ /g, '')}`" class="flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm font-bold hover:bg-white/10">
          <AppIcon name="phone" :size="18" /><span class="hidden sm:inline">{{ support.phone }}</span><span class="sm:hidden">Call</span>
        </a>
      </div>
    </header>

    <main class="relative z-10 mx-auto flex min-h-0 w-full max-w-6xl flex-1 flex-col justify-center px-4 md:px-8">
      <p v-if="offer.loading && !offer.data" class="text-white/70">Loading the offer…</p>

      <div v-else-if="offer.data?.isActive && !offer.data.isMembersOnly" class="grid items-center gap-[min(4vh,2.5rem)] md:grid-cols-[1.1fr_0.9fr] md:gap-14">
        <div class="min-w-0">
          <p class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-sm font-bold text-accent ring-1 ring-white/15"><AppIcon name="leaf" :size="15" />{{ offer.data.name }}</p>
          <h1 class="mt-[min(2.5vh,1.25rem)] text-[clamp(2rem,9vw,4.75rem)] leading-[0.95] font-black tracking-tight uppercase md:text-[clamp(2.5rem,6vh,4.75rem)]">{{ offer.data.headline }}</h1>
          <p v-if="offer.data.rewardLabel" class="mt-[min(2vh,1rem)] inline-block -rotate-1 rounded-2xl bg-accent px-4 py-1.5 text-[clamp(1.25rem,5.5vw,2.25rem)] font-black text-primary" data-testid="offer-reward">{{ offer.data.rewardLabel }}</p>
          <p v-if="offer.data.offerText" class="mt-[min(2vh,1.25rem)] line-clamp-3 max-w-md text-[clamp(1rem,2.4vh,1.125rem)] leading-6 text-white/80">{{ offer.data.offerText }}</p>
        </div>
        <div class="hidden md:block" data-testid="offer-packages">
          <div class="relative overflow-hidden rounded-[2.5rem] rounded-tl-[6rem] border-4 border-white/15 bg-white/[0.06] p-8 shadow-2xl shadow-black/30">
            <img v-if="offer.data.heroImage" :src="offer.data.heroImage" alt="" class="absolute inset-0 size-full object-cover opacity-25" />
            <p class="relative text-lg font-black text-accent">Pick the care that fits your lawn</p>
            <ol class="relative mt-5 space-y-4">
              <li v-for="(item, index) in offer.data.packages" :key="item.name" class="rounded-2xl bg-primary/70 p-4 ring-1 ring-white/10 backdrop-blur-sm">
                <div class="flex items-center gap-3">
                  <span class="h-2 rounded-full bg-accent" :style="{ width: `${2.5 + index * 1.75}rem` }" aria-hidden="true" />
                  <h2 class="text-xl font-black">{{ item.name }}</h2>
                </div>
                <p class="mt-1.5 text-sm leading-5 text-white/75">{{ item.summary }}</p>
              </li>
            </ol>
          </div>
        </div>
        <ul v-if="offer.data.packages?.length" class="flex flex-wrap gap-2 md:hidden" aria-label="Packages">
          <li v-for="item in offer.data.packages" :key="item.name" class="rounded-full bg-white/10 px-3 py-1 text-sm font-bold ring-1 ring-white/15">{{ item.name }}</li>
        </ul>
      </div>

      <div v-else-if="offer.data?.isMembersOnly" class="max-w-xl" data-testid="offer-members-only">
        <p class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-sm font-bold text-accent ring-1 ring-white/15"><AppIcon name="leaf" :size="15" />Evergro Landscapers</p>
        <h1 class="mt-[min(2.5vh,1.25rem)] text-[clamp(2.25rem,11vw,4.75rem)] leading-[0.95] font-black tracking-tight uppercase md:text-[clamp(2.5rem,7vh,4.75rem)]">Log in to see this offer</h1>
        <p class="mt-[min(2.5vh,1.5rem)] max-w-md text-[clamp(1rem,2.4vh,1.125rem)] leading-6 text-white/80">This offer is for our customers. Log in to your portal and it will be waiting on Home.</p>
      </div>

      <div v-else class="max-w-xl" data-testid="offer-ended">
        <p class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-sm font-bold text-accent ring-1 ring-white/15"><AppIcon name="leaf" :size="15" />Evergro Landscapers</p>
        <h1 class="mt-[min(2.5vh,1.25rem)] text-[clamp(2.25rem,11vw,4.75rem)] leading-[0.95] font-black tracking-tight uppercase md:text-[clamp(2.5rem,7vh,4.75rem)]">This offer has ended</h1>
        <p class="mt-[min(2.5vh,1.5rem)] max-w-md text-[clamp(1rem,2.4vh,1.125rem)] leading-6 text-white/80">We still look after lawns across Gauteng. Measure your lawn on the map and see your price in a minute, at our standard rates.</p>
      </div>
    </main>

    <footer class="safe-bottom relative z-10 shrink-0 pt-3 pb-3 md:pb-8">
      <div class="mx-auto max-w-6xl px-4 md:px-8">
        <router-link v-if="offer.data?.isActive && !offer.data.isMembersOnly" :to="`/offer/${offer.data.slug}/address`" data-testid="offer-cta" :class="buttonClass">{{ offer.data.callToAction }}<AppIcon name="arrow" :size="18" /></router-link>
        <a v-else-if="offer.data?.isMembersOnly" href="/login?redirect-to=/portal" data-testid="offer-login" :class="buttonClass">Log in<AppIcon name="arrow" :size="18" /></a>
        <router-link v-else-if="offer.data" to="/offer/standard/address" data-testid="offer-standard" :class="buttonClass">Get your price without the offer<AppIcon name="arrow" :size="18" /></router-link>
        <p class="mt-2 flex flex-wrap items-center gap-x-3 text-sm text-white/65">
          <button v-if="isPublic && offer.data?.terms" type="button" class="min-h-11 font-bold underline underline-offset-4" data-testid="offer-details-open" @click="isDetailsOpen = true">Terms</button>
          <template v-else-if="support.whatsapp">
            <a :href="`https://wa.me/${support.whatsapp}`" target="_blank" rel="noopener" class="flex min-h-11 items-center font-bold underline underline-offset-4">WhatsApp us</a>
          </template>
          <span v-if="isPublic">No contract, cancel any time</span>
          <span v-if="isPublic && offer.data?.endsOn" class="font-bold text-accent">{{ formatEndsOn(offer.data.endsOn) }}</span>
        </p>
      </div>
    </footer>

    <div v-if="isDetailsOpen && offer.data" class="absolute inset-0 z-20 flex items-end bg-black/60 md:items-center md:justify-center" role="dialog" aria-modal="true" aria-label="Terms" data-testid="offer-details" @click.self="isDetailsOpen = false">
      <div class="safe-bottom max-h-[80dvh] w-full overflow-y-auto rounded-t-3xl bg-white p-6 text-primary md:max-w-lg md:rounded-3xl">
        <div class="flex items-start justify-between gap-3">
          <h2 class="text-xl font-black">Terms: {{ offer.data.name }}</h2>
          <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-primary-soft" aria-label="Close" @click="isDetailsOpen = false"><AppIcon name="close" :size="18" /></button>
        </div>
        <p v-if="offer.data.endsOn" class="mt-1 text-sm text-primary/70">{{ formatEndsOn(offer.data.endsOn) }}</p>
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
