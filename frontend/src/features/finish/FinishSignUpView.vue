<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import { logout } from "@/config/session";
import { useFinishSignUp, useRestartSignUp } from "@/data/useFinishSignUp";
import { getErrorMessage } from "@/data/useQuote";
import { getPhoneLink, getWhatsappLink, usePublicSupport } from "@/data/useSupport";

const router = useRouter();
const owed = useFinishSignUp();
const support = usePublicSupport();
const restart = useRestartSignUp();
const error = ref("");

async function startAgain() {
  error.value = "";
  try {
    await restart.submit();
    await owed.reload();
  } catch (failure) {
    error.value = getErrorMessage(failure);
  }
}
const amount = computed(() => `R${Number(owed.data?.amountNow ?? 0).toFixed(2).replace(/\.00$/, "")}`);
const reason = computed(() =>
  owed.data?.invoice ? "Pay your first invoice to open your portal and book your first visit." : "Save your card to open your portal and book your first visit.",
);
</script>

<template>
  <ThumbPage max-width="max-w-xl">
    <AsyncState :resource="owed" empty-text="Nothing to finish.">
      <AppCard v-if="owed.data?.isCancelled" data-testid="sign-up-cancelled">
        <h1 class="text-2xl font-semibold text-primary">Your sign-up was cancelled</h1>
        <p class="mt-2 text-base text-primary/70">It was not paid in time, so no visit is booked and nothing is owed. You can start again with the same plan for the same address.</p>
        <p v-if="error" class="mt-3 text-sm text-red-700" role="alert">{{ error }}</p>
        <AppButton class="mt-6 w-full" data-testid="start-again" :disabled="restart.loading" @click="startAgain">Start again</AppButton>
      </AppCard>
      <AppCard v-else>
        <h1 class="text-2xl font-semibold text-primary">Finish your sign-up</h1>
        <p class="mt-2 text-base text-primary/70">{{ reason }}</p>
        <p class="mt-5 text-sm text-primary/60">To pay now</p>
        <p class="text-3xl font-semibold text-primary" data-testid="finish-amount">{{ amount }}</p>
        <AppButton class="mt-6 w-full" data-testid="finish-pay" @click="router.push(owed.data!.redirect)">Pay {{ amount }} now</AppButton>
      </AppCard>
    </AsyncState>
    <!-- This screen has no header or tabs, so help and the way out are here -->
    <nav aria-label="Help" class="mt-6 flex flex-wrap justify-center gap-x-6 text-sm font-bold text-primary">
      <a v-if="support.phone" :href="getPhoneLink(support.phone)" class="flex min-h-11 items-center underline underline-offset-4">Call us</a>
      <a v-if="support.whatsapp" :href="getWhatsappLink(support.whatsapp)" target="_blank" rel="noopener" class="flex min-h-11 items-center underline underline-offset-4">WhatsApp us</a>
      <button type="button" class="min-h-11 underline underline-offset-4" data-testid="finish-logout" @click="logout">Log out</button>
    </nav>
  </ThumbPage>
</template>
