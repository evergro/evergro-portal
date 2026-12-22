<script setup lang="ts">
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import type { Visit } from "@/types";

// Visits held for an overdue invoice (spec 069). "passed": the day went by on hold and nothing is left to pay here
defineProps<{ hold: NonNullable<Visit["hold"]> }>();
</script>

<template>
  <AppCard data-testid="visit-hold" class="!border-amber-300 !bg-amber-50">
    <div class="flex gap-3">
      <span class="grid size-9 shrink-0 place-items-center rounded-xl bg-amber-100 text-amber-800"><AppIcon name="lock" :size="19" /></span>
      <div class="min-w-0">
        <template v-if="hold === 'active'">
          <p class="font-extrabold text-primary">Your visits are on hold</p>
          <p class="mt-1 text-sm leading-6 text-primary/70">An invoice is overdue. Pay what is overdue and your visits carry on.</p>
        </template>
        <template v-else>
          <p class="font-extrabold text-primary">This visit was on hold</p>
          <p class="mt-1 text-sm leading-6 text-primary/70">An invoice was overdue on the day. Phone us if you have a question.</p>
        </template>
      </div>
    </div>
    <router-link v-if="hold === 'active'" to="/portal/account/payments/checkout" class="mt-4 block" data-testid="visit-hold-pay">
      <AppButton>Pay now</AppButton>
    </router-link>
  </AppCard>
</template>
