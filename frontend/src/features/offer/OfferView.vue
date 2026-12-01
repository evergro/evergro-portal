<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { formatEndsOn, useOffer } from "@/data/useOffer";
import { usePublicSupport } from "@/data/useSupport";
import PromoShell from "@/features/promo/components/PromoShell.vue";
import { usePromoFlow } from "@/features/promo/usePromoFlow";

const route = useRoute();
const campaign = String(route.params.campaign ?? "");
usePromoFlow().state.campaign = campaign;
const offer = useOffer(campaign);
const support = usePublicSupport();
const current = computed(() => offer.data);
</script>

<template>
  <PromoShell dark>
    <section class="relative min-h-[calc(100dvh-4rem)] overflow-hidden bg-primary text-white md:min-h-[calc(100dvh-5rem)]" data-testid="offer">
      <svg class="pointer-events-none absolute -right-48 -bottom-12 w-[46rem] max-w-none md:-right-24 md:-bottom-10" viewBox="0 0 700 300" fill="none" aria-hidden="true">
        <path d="M0 220C150 150 300 290 480 190S650 120 700 150" stroke="#E5D403" stroke-width="10" stroke-linecap="round" />
        <path d="M0 260C150 190 300 330 480 230S650 160 700 190" stroke="#E5D403" stroke-opacity=".28" stroke-width="26" stroke-linecap="round" />
      </svg>

      <p v-if="offer.loading && !current" class="relative mx-auto max-w-6xl px-4 py-24 text-white/70 md:px-8">Loading the offer…</p>

      <div v-else-if="current?.isActive" class="relative mx-auto grid max-w-6xl gap-10 px-4 pt-6 pb-28 md:grid-cols-[1.1fr_0.9fr] md:items-center md:gap-14 md:px-8 md:pt-12 md:pb-36">
        <div>
          <p class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-sm font-bold text-accent ring-1 ring-white/15">
            <AppIcon name="leaf" :size="15" />{{ current.name }}
          </p>
          <h1 class="mt-5 text-[2.75rem] leading-[0.95] font-black tracking-tight uppercase md:text-[4.75rem]">{{ current.headline }}</h1>
          <p v-if="current.rewardLabel" class="mt-4 inline-block -rotate-1 rounded-2xl bg-accent px-4 py-2 text-[1.75rem] font-black text-primary md:text-[2.25rem]" data-testid="offer-reward">{{ current.rewardLabel }}</p>
          <p v-if="current.offerText" class="mt-6 max-w-md text-lg leading-7 whitespace-pre-line text-white/80">{{ current.offerText }}</p>
          <router-link
            :to="`/offer/${current.slug}/address`"
            data-testid="offer-cta"
            class="mt-8 flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent px-8 text-lg font-extrabold text-primary shadow-lg sm:inline-flex sm:w-auto shadow-black/25 focus-visible:ring-4 focus-visible:ring-white/60 focus-visible:outline-none active:scale-[0.98]"
          >{{ current.callToAction }}<AppIcon name="arrow" :size="18" /></router-link>
          <p class="mt-4 text-sm text-white/55">No contract · Cancel any time<template v-if="current.endsOn"> · {{ formatEndsOn(current.endsOn) }}</template></p>
        </div>
        <div v-if="current.heroImage" class="relative max-md:-mx-1">
          <div class="overflow-hidden rounded-[2.5rem] rounded-tl-[6rem] border-4 border-white/15 shadow-2xl shadow-black/30">
            <img :src="current.heroImage" :alt="current.headline" class="aspect-[4/3] w-full object-cover md:aspect-[4/5]" />
          </div>
        </div>
      </div>

      <div v-else class="relative mx-auto grid max-w-6xl gap-10 px-4 pt-6 pb-28 md:px-8 md:pt-12 md:pb-36" data-testid="offer-ended">
        <div class="max-w-xl">
          <p class="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-sm font-bold text-accent ring-1 ring-white/15"><AppIcon name="leaf" :size="15" />Evergro Landscapers</p>
          <h1 class="mt-5 text-[2.75rem] leading-[0.95] font-black tracking-tight uppercase md:text-[4.75rem]">This offer has ended</h1>
          <p class="mt-6 text-lg leading-7 text-white/80">We still look after lawns across Gauteng. Measure your lawn on the map and see your price in a minute, at our standard rates.</p>
          <router-link
            to="/offer/standard/address"
            data-testid="offer-standard"
            class="mt-8 flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent px-8 text-lg font-extrabold text-primary shadow-lg shadow-black/25 focus-visible:ring-4 focus-visible:ring-white/60 focus-visible:outline-none active:scale-[0.98] sm:inline-flex sm:w-auto"
          >Get your price without the offer<AppIcon name="arrow" :size="18" /></router-link>
          <div class="mt-4 flex flex-wrap gap-3">
            <a v-if="support.phone" :href="`tel:${support.phone.replace(/ /g, '')}`" data-testid="offer-ended-call" class="flex min-h-12 items-center gap-2 rounded-2xl border border-white/25 px-5 font-bold"><AppIcon name="phone" :size="18" />Call {{ support.phone }}</a>
            <a v-if="support.whatsapp" :href="`https://wa.me/${support.whatsapp}`" target="_blank" rel="noopener" class="flex min-h-12 items-center gap-2 rounded-2xl border border-white/25 px-5 font-bold"><AppIcon name="message" :size="18" />WhatsApp</a>
          </div>
        </div>
      </div>
    </section>
  </PromoShell>
</template>
