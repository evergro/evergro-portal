<script setup lang="ts">
import { getStars, useGoogleRating } from "@/data/useGoogleRating";

// One line on the dark offer pages: the stars, the rating and the count, linked to Google (spec 039). The offer page
// never scrolls, so the reviews themselves are on the landing page; nothing shows without a cached rating.
const rating = useGoogleRating();
</script>

<template>
  <a
    v-if="rating.data"
    :href="rating.data.url ?? undefined"
    target="_blank"
    rel="noopener"
    class="inline-flex min-h-11 flex-wrap items-center gap-x-2 text-sm text-white/80"
    data-testid="google-rating"
    :aria-label="`${rating.data.rating} out of 5 stars from ${rating.data.count} Google reviews`"
  >
    <span class="text-base tracking-wider text-accent" aria-hidden="true">{{ getStars(rating.data.rating) }}</span>
    <span class="font-bold text-white">{{ rating.data.rating.toFixed(1) }}</span>
    <span class="underline underline-offset-4">{{ rating.data.count }} Google reviews</span>
  </a>
</template>
