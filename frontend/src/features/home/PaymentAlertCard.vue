<script setup lang="ts">
import { computed } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import type { PaymentAlert } from "@/types";
import { getPaymentWords } from "./homeAlert";

// A declined card or an overdue invoice (spec 073)
const props = defineProps<{ alert: PaymentAlert; isOnHold: boolean }>();
const words = computed(() => getPaymentWords(props.alert, props.isOnHold));
</script>

<template>
  <AppCard data-testid="payment-alert" role="alert" class="mb-5 !border-red-200 !bg-red-50">
    <div class="flex gap-3">
      <span class="grid size-9 shrink-0 place-items-center rounded-xl bg-red-100 text-red-700"><AppIcon name="card" :size="19" /></span>
      <div class="min-w-0">
        <p class="font-extrabold text-primary">{{ words.title }}</p>
        <p class="mt-1 text-sm leading-6 break-words text-primary/70">{{ words.body }}</p>
      </div>
    </div>
    <router-link :to="words.to" class="mt-4 block sm:w-fit" data-testid="payment-alert-action">
      <AppButton>{{ words.action }}</AppButton>
    </router-link>
  </AppCard>
</template>
