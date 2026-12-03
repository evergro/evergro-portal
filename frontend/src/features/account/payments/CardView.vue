<script setup lang="ts">
import ThumbPage from "@/components/ThumbPage.vue";
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { usePaymentMethod, useStartCardUpdate } from "@/data/usePayments";
import PaymentCardDisplay from "./PaymentCardDisplay.vue";
import { useCheckoutFrame } from "./useCheckoutFrame";
import { offerStep, usePromoFlow } from "@/features/promo/usePromoFlow";

const card = usePaymentMethod();
const cardCheck = useStartCardUpdate();
const step = ref<"card" | "notice" | "pay" | "success">("card");
const toast = ref("");
const frame = ref<HTMLIFrameElement>();
const { height, isOverlayOpen, isPaid } = useCheckoutFrame(frame);
const route = useRoute();
const router = useRouter();
// Start this plan sends a customer without a card here and back (spec 028). Only a portal path, never another site
const returnPath = computed(() => (typeof route.query.return === "string" && route.query.return.startsWith("/portal/") ? route.query.return : ""));
// Straight after a sign-up from an offer (spec 029): the card check is the last step, then the offer's success screen
const isFirst = computed(() => route.query.first === "1");
const signUp = usePromoFlow().state.signUp;
const getDonePath = (card: "saved" | "skipped") => ({ path: offerStep("done"), query: { outcome: "signed-up", card } });

const amount = computed(() => `R${Number(cardCheck.data?.amount ?? 0).toFixed(2).replace(/\.00$/, "")}`);

async function startUpdate() {
  await cardCheck.submit();
  step.value = "notice";
}

// Paystack took the card check: the server has saved the card, so read it again
watch(isPaid, (paid) => {
  if (!paid) return;
  step.value = "success";
  card.reload();
  toast.value = "Your card was updated";
  window.setTimeout(() => {
    toast.value = "";
    if (isFirst.value) router.replace(getDonePath("saved"));
    else if (returnPath.value) router.replace(returnPath.value);
  }, 2200);
});
</script>

<template>
  <ThumbPage :max-width="step === 'pay' ? 'max-w-6xl' : 'max-w-lg'">
    <AppCard v-if="isFirst && step !== 'success'" class="mb-5 !border-0 !bg-primary text-white" data-testid="card-first">
      <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Your plan is booked</p>
      <p class="mt-1 text-xl font-black">One last step: your card</p>
      <p class="mt-2 text-sm leading-6 text-white/80">Your {{ signUp?.packageName ?? "" }} plan is ready. Add the card that pays your monthly invoice, so you never have to think about it.</p>
      <router-link :to="getDonePath('skipped')" class="mt-3 inline-block text-sm font-bold underline underline-offset-4" data-testid="card-first-skip">Skip for now</router-link>
    </AppCard>
    <AsyncState v-if="step === 'card'" :resource="card">
      <PaymentCardDisplay v-if="card.data" :card="card.data" />
      <div class="mt-8"><AppButton :disabled="cardCheck.loading" @click="startUpdate">Update card</AppButton></div>
      <template #empty>
        <AppCard class="text-center">
          <p class="text-xl font-black text-primary">No card yet</p>
          <p class="mt-2 text-sm text-stone-500">Add a card so your monthly invoice is paid on time.</p>
          <div class="mt-6"><AppButton :disabled="cardCheck.loading" @click="startUpdate">Add card</AppButton></div>
        </AppCard>
      </template>
    </AsyncState>
    <AppCard v-else-if="step === 'notice'">
      <span class="grid size-12 place-items-center rounded-2xl bg-accent-soft text-primary">{{ amount }}</span>
      <p class="mt-5 text-xl font-black text-primary">A quick card check</p>
      <p class="mt-2 text-sm leading-6 text-stone-600">We charge {{ amount }} to check your card. It comes off your next invoice.</p>
      <div class="mt-6"><AppButton @click="step = 'pay'">Continue</AppButton></div>
    </AppCard>
    <iframe
      v-else-if="step === 'pay' && cardCheck.data"
      ref="frame"
      :src="`${cardCheck.data.url}?embed=1`"
      title="Card check"
      data-testid="card-check-frame"
      class="w-full border-0 bg-transparent"
      :class="isOverlayOpen ? 'fixed inset-0 z-50 !h-dvh' : 'block'"
      :style="{ height: `${height}px` }"
    />
    <AppCard v-else-if="step === 'success'" class="text-center">
      <span class="mx-auto grid size-14 place-items-center rounded-full bg-emerald-100 text-2xl font-black text-emerald-700">✓</span>
      <p class="mt-5 text-xl font-black text-primary">Card updated</p>
      <p class="mt-2 text-sm text-stone-500">Your new card is ready for future payments. The {{ amount }} comes off your next invoice.</p>
      <div class="mt-6"><AppButton @click="step = 'card'">Done</AppButton></div>
    </AppCard>
    <p v-if="step === 'card' && cardCheck.error" role="alert" class="mt-4 text-center text-sm font-bold text-red-700">
      We couldn’t start the card check. Please try again.
    </p>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
