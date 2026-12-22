<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { useFinishSignUp } from "@/data/useFinishSignUp";

const router = useRouter();
const owed = useFinishSignUp();
const amount = computed(() => `R${Number(owed.data?.amountNow ?? 0).toFixed(2).replace(/\.00$/, "")}`);
const reason = computed(() =>
  owed.data?.invoice ? "Pay your first invoice to open your portal and book your first visit." : "Save your card to open your portal and book your first visit.",
);
</script>

<template>
  <ThumbPage max-width="max-w-xl">
    <AsyncState :resource="owed" empty-text="Nothing to finish.">
      <AppCard>
        <h1 class="text-2xl font-semibold text-primary">Finish your sign-up</h1>
        <p class="mt-2 text-base text-primary/70">{{ reason }}</p>
        <p class="mt-5 text-sm text-primary/60">To pay now</p>
        <p class="text-3xl font-semibold text-primary" data-testid="finish-amount">{{ amount }}</p>
        <AppButton class="mt-6 w-full" data-testid="finish-pay" @click="router.push(owed.data!.redirect)">Pay {{ amount }} now</AppButton>
      </AppCard>
    </AsyncState>
  </ThumbPage>
</template>
