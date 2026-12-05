<script setup lang="ts">
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { formatEndsOn } from "@/data/useOffer";
import GoogleRatingLine from "@/features/promo/components/GoogleRatingLine.vue";
import SupportMenu from "@/features/promo/components/SupportMenu.vue";
import { getStoryFooter } from "@/features/promo/phoneScreen";
import type { Offer } from "@/types";

// The offer on a phone (spec 049 Decision 15, the owner's mockup): the hero photo full-bleed under a dark green
// gradient, the story's segments, Skip, then the words and the button at the bottom where a thumb reaches. Never scrolls.
const props = defineProps<{ offer: Offer; isRewardShown: boolean }>();
defineEmits<{ terms: [] }>();
const next = computed(() => `/offer/${props.offer.slug}/address`);
const footer = computed(() => getStoryFooter(props.offer.rewardLabel, props.offer.endsOn ? formatEndsOn(props.offer.endsOn) : null));
// The story's parts: this offer, the address, the questions, the price
const SEGMENTS = 4;
</script>

<template>
  <div class="relative flex h-dvh flex-col overflow-hidden bg-primary text-white" data-testid="offer-story">
    <img v-if="offer.heroImage" :src="offer.heroImage" alt="" class="absolute inset-0 size-full object-cover object-[50%_30%]" data-testid="offer-hero-mobile" />
    <div v-else class="mowing absolute inset-0" aria-hidden="true" />
    <div class="absolute inset-0 bg-gradient-to-b from-black/45 via-primary/55 via-45% to-primary to-80%" aria-hidden="true" />

    <header class="safe-top relative z-10 px-4 pt-2">
      <div class="flex gap-1.5" role="progressbar" :aria-valuenow="1" aria-valuemin="1" :aria-valuemax="SEGMENTS" :aria-label="`Step 1 of ${SEGMENTS}`">
        <span v-for="index in SEGMENTS" :key="index" class="h-1 flex-1 rounded-full" :class="index === 1 ? 'bg-accent' : 'bg-white/30'" />
      </div>
      <!-- As in the mockup: no logo on the photo, the campaign pill names the offer -->
      <div class="mt-3 flex items-center justify-end gap-2">
        <div class="flex items-center gap-2">
          <SupportMenu dark />
          <router-link :to="next" class="grid min-h-11 place-items-center rounded-full bg-black/30 px-4 text-sm font-extrabold backdrop-blur-sm" data-testid="offer-skip">Skip</router-link>
        </div>
      </div>
    </header>

    <main class="relative z-10 mt-auto flex flex-col items-start gap-3 px-4 pb-2">
      <p v-if="offer.invitedBy" class="inline-flex items-center gap-2 rounded-full bg-accent px-3 py-1 text-xs font-extrabold text-primary" data-testid="offer-invited-by"><AppIcon name="leaf" :size="14" />{{ offer.invitedBy }} invited you</p>
      <p v-else class="inline-flex items-center gap-2 rounded-full bg-accent px-3 py-1 text-xs font-extrabold text-primary"><AppIcon name="leaf" :size="14" />{{ offer.name }}</p>
      <h1 class="text-[clamp(2.25rem,11vw,3.25rem)] leading-[0.92] font-black tracking-tight uppercase">{{ offer.headline }}</h1>
      <p v-if="isRewardShown" class="rounded-2xl bg-accent px-4 py-1.5 text-[clamp(1.5rem,7vw,2rem)] leading-none font-black text-primary" data-testid="offer-reward">{{ offer.rewardLabel }}</p>
      <p v-if="offer.offerText" class="line-clamp-3 text-base leading-6 text-white/85">{{ offer.offerText }}</p>
      <GoogleRatingLine />
    </main>

    <footer class="safe-bottom relative z-10 px-4 pt-2">
      <router-link :to="next" class="flex h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent text-lg font-extrabold text-primary shadow-lg shadow-black/30 active:scale-[0.98] motion-reduce:active:scale-100" data-testid="offer-cta">{{ offer.callToAction }}<AppIcon name="arrow" :size="18" /></router-link>
      <div class="mt-2 flex flex-col items-center text-center text-xs text-white/75" data-testid="offer-info">
        <button v-if="offer.terms" type="button" class="min-h-11 px-3 font-bold underline underline-offset-4" data-testid="offer-details-open" @click="$emit('terms')">Terms and conditions</button>
        <p class="font-bold text-accent" data-testid="offer-story-footer">{{ footer.join(" · ") }}</p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.mowing {
  background: repeating-linear-gradient(90deg, #0f5c3a 0 3.5rem, #0b4a2e 3.5rem 7rem);
}
</style>
