<script setup lang="ts">
import { ref } from "vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { formatDay, formatMoney, useDismissQuoteCard } from "@/data/useQuote";
import type { HomeData } from "@/types";

// A quote waiting for an answer (spec 050). The X is remembered on the server for this person and this quote
const props = defineProps<{ quote: HomeData["openQuote"] }>();
const dismiss = useDismissQuoteCard();
const isClosed = ref(false);

async function close() {
  isClosed.value = true;
  try {
    await dismiss.submit({ name: props.quote?.id });
  } catch {
    isClosed.value = false;
  }
}
</script>

<template>
  <AppCard v-if="quote && !isClosed" data-testid="open-quote-card" class="relative mb-5">
    <button type="button" class="absolute right-2 top-2 grid size-11 place-items-center rounded-full text-primary/60 hover:bg-primary-soft" aria-label="Close" data-testid="open-quote-close" @click="close"><AppIcon name="close" :size="18" /></button>
    <div class="flex gap-3 pr-10">
      <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-accent text-primary"><AppIcon name="spark" :size="20" /></span>
      <div class="min-w-0">
        <p class="font-extrabold text-primary">Your quote is ready</p>
        <p class="mt-0.5 text-sm text-stone-500">{{ formatMoney(quote.total) }} · valid until {{ formatDay(quote.validTill) }}</p>
        <router-link :to="`/portal/quotes/${quote.id}`" class="mt-1 inline-flex min-h-11 items-center gap-1.5 text-sm font-bold text-primary" data-testid="open-quote-review">Review quote<AppIcon name="arrow" :size="16" /></router-link>
      </div>
    </div>
  </AppCard>
</template>
