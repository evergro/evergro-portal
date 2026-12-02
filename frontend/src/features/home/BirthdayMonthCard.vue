<script setup lang="ts">
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import type { HomeData } from "@/types";

// Shown in the month before a Premium customer's birthday month, when that invoice gets the discount (spec 033)
defineProps<{ birthdayMonth: HomeData["birthdayMonth"] }>();
</script>

<template>
  <AppCard v-if="birthdayMonth" data-testid="birthday-month" class="mb-5 !border-accent/50 !bg-accent-soft">
    <div class="flex items-center gap-3">
      <span class="grid size-9 shrink-0 place-items-center rounded-xl bg-accent text-primary"><AppIcon name="gift" :size="19" /></span>
      <div>
        <p class="font-extrabold text-primary">Happy birthday month ahead</p>
        <p class="text-sm leading-6 text-primary/70">Your {{ birthdayMonth.month }} invoice is {{ birthdayMonth.percent }}% off.</p>
      </div>
    </div>
  </AppCard>
</template>
