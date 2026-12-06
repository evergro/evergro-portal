<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";
import { offerStep } from "../usePromoFlow";
import JourneyProgress from "./JourneyProgress.vue";

// The one shell of every step from the address on: a header with Back, the progress bar of the steps before the price, and Close; a content
// area that scrolls only inside itself when a step really is long; and one footer for the step's main button.
// The page itself never scrolls (spec 025, round 4).
// `isStory`: on a phone the step reads as the next page of the offer's story (spec 049 Decision 16): its picture full-bleed
// behind a dark gradient, the content at the bottom. From md up nothing changes.
defineProps<{ progress?: number; backTo?: string; hasNoClose?: boolean; isWide?: boolean; isStory?: boolean; storyImage?: string | null }>();
</script>

<template>
  <div class="relative flex h-dvh flex-col overflow-hidden bg-primary text-white" data-testid="offer-step">
    <template v-if="isStory">
      <img v-if="storyImage" :src="storyImage" alt="" class="absolute inset-0 size-full object-cover md:hidden" data-testid="step-story-image" />
      <div class="absolute inset-0 bg-gradient-to-b from-black/45 via-primary/60 via-40% to-primary to-70% md:hidden" aria-hidden="true" />
    </template>
    <header class="safe-top relative z-10 shrink-0">
      <div class="mx-auto flex h-14 w-full max-w-5xl items-center gap-3 px-4 md:px-8">
        <router-link v-if="backTo" :to="backTo" class="grid size-11 shrink-0 place-items-center rounded-full bg-white/10 hover:bg-white/15" aria-label="Back"><AppIcon name="back" :size="20" /></router-link>
        <slot name="back" />
        <JourneyProgress v-if="progress !== undefined" :progress="progress" class="flex-1" />
        <span v-else class="flex-1" />
        <slot name="actions" />
        <router-link v-if="!hasNoClose" :to="offerStep()" class="grid size-11 shrink-0 place-items-center rounded-full bg-white/10 hover:bg-white/15" aria-label="Close"><AppIcon name="close" :size="20" /></router-link>
      </div>
    </header>
    <main class="promo-scroll relative z-0 min-h-0 flex-1 overflow-y-auto">
      <div class="mx-auto flex min-h-full w-full max-w-5xl flex-col px-4 py-4 md:px-8">
        <div v-if="isWide" class="w-full"><slot /></div>
        <div v-else class="grid w-full gap-8 md:my-auto md:grid-cols-2 md:items-center md:gap-14" :class="isStory ? 'mt-auto' : 'my-auto'">
          <div class="mx-auto w-full max-w-md md:mx-0"><slot /></div>
          <slot name="aside" />
        </div>
      </div>
    </main>
    <footer v-if="$slots.footer" class="safe-bottom relative z-10 shrink-0 pt-3">
      <div class="mx-auto w-full max-w-5xl px-4 md:px-8"><div class="mx-auto w-full" :class="isWide ? 'md:ml-auto md:mr-0 md:max-w-xs' : 'max-w-md md:mx-0'"><slot name="footer" /></div></div>
    </footer>
  </div>
</template>
