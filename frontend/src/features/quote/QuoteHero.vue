<script setup lang="ts">
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { formatDay } from "@/data/useQuote";
import type { SharedQuote } from "@/types";

// A plain green block, no yellow strokes (owner, 2026-12-05)
const props = defineProps<{ quote: SharedQuote }>();
const headline = computed(() => `Hi ${props.quote.customerName}, your ${props.quote.kind === "plan" ? "plan" : "quote"} is ${props.quote.status === "open" ? "ready" : "here"}.`);
</script>

<template>
  <section class="rounded-[2rem] bg-primary p-6 text-white md:p-9">
    <div class="flex flex-wrap items-center gap-2">
      <span class="inline-flex items-center gap-2 rounded-full bg-accent px-3.5 py-1.5 text-xs font-extrabold text-primary"><AppIcon name="spark" :size="14" />Quote {{ quote.name }}</span>
      <span v-if="quote.status === 'accepted'" class="rounded-full bg-white px-3 py-1.5 text-xs font-extrabold text-primary" data-testid="quote-accepted-badge">Accepted</span>
      <span v-if="quote.status === 'open' && quote.validTill" class="rounded-full bg-white/10 px-3 py-1.5 text-xs font-bold">Valid until {{ formatDay(quote.validTill) }}</span>
    </div>
    <h1 class="mt-4 max-w-xl text-2xl font-black leading-tight tracking-tight md:text-4xl">{{ headline }}</h1>
    <p v-if="quote.property" class="mt-3 flex items-center gap-2 text-sm font-semibold text-white/80"><AppIcon name="pin" :size="16" class="shrink-0 text-accent" />{{ quote.property }}</p>
  </section>
</template>
