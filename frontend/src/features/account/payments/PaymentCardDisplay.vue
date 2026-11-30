<script setup lang="ts">
import type { PaymentCard } from "@/types";
defineProps<{ card: PaymentCard }>();
</script>

<template>
  <!-- No aspect ratio: Safari keeps an aspect-ratio box at its ratio height and clips the expiry row, so the card grows with its content -->
  <div class="relative flex min-h-56 w-full flex-col overflow-hidden rounded-3xl bg-gradient-to-br from-primary via-emerald-900 to-primary p-5 md:min-h-64 md:p-6 text-white shadow-2xl shadow-primary/20">
    <div class="absolute -top-16 -right-12 size-48 rounded-full border border-white/10" />
    <div class="absolute -right-5 -bottom-24 size-56 rounded-full bg-accent/10" />
    <div class="relative flex flex-1 flex-col">
      <div class="flex items-start justify-between gap-3">
        <span class="h-9 w-12 shrink-0 rounded-lg bg-gradient-to-br from-accent to-amber-200 shadow-inner" />
        <svg v-if="card.type === 'Visa'" viewBox="0 0 80 28" class="w-16 fill-white" aria-label="Visa"><text x="2" y="22" font-size="25" font-weight="900" font-style="italic">VISA</text></svg>
        <svg v-else-if="card.type === 'Mastercard'" viewBox="0 0 70 42" class="w-14" aria-label="Mastercard"><circle cx="27" cy="21" r="18" fill="#fff" opacity=".85"/><circle cx="43" cy="21" r="18" fill="#e5d403" opacity=".85"/></svg>
        <span v-else class="min-w-0 truncate text-lg font-black tracking-wide">{{ card.type }}</span>
      </div>
      <p class="mt-auto text-lg font-semibold tracking-[0.14em] sm:text-xl sm:tracking-[0.18em] md:text-2xl">•••• •••• •••• {{ card.last4 }}</p>
      <div class="mt-5 flex justify-between gap-3 text-xs">
        <!-- Paystack gives no name on the card, so the label hides when it is empty -->
        <div v-if="card.cardholder" class="min-w-0"><p class="text-white/45">CARDHOLDER</p><p class="mt-1 truncate font-bold tracking-wider">{{ card.cardholder }}</p></div>
        <div class="ml-auto shrink-0 whitespace-nowrap"><p class="text-white/45">EXPIRES</p><p class="mt-1 font-bold">{{ card.expiry }}</p></div>
      </div>
    </div>
  </div>
</template>
