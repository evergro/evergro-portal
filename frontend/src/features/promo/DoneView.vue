<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { getPhoneLink, getWhatsappLink, usePublicSupport } from "@/data/useSupport";
import StepShell from "./components/StepShell.vue";
import { getJourneyProgress, usePromoFlow } from "./usePromoFlow";

const route = useRoute();
const { reset } = usePromoFlow();
const support = usePublicSupport();
const outcome = computed(() => String(route.query.outcome ?? "priced"));
const message = computed(
  () =>
    ({
      waitlist: ["You are on the waitlist.", "We do not work in your area yet. We will tell you the day we start near you."],
      quote: ["We will send your quote soon.", "We will measure your lawn by hand and phone you with a price."],
      priced: ["Thanks! We have your offer.", "A team member will phone you to confirm your plan and your first visit."],
    })[outcome.value] ?? ["Thanks!", "We will be in touch."],
);
</script>

<template>
  <StepShell is-wide :progress="getJourneyProgress('done')" has-no-close>
    <div class="mx-auto max-w-md py-4 text-center" data-testid="offer-done">
      <span class="mx-auto grid size-16 place-items-center rounded-full bg-accent text-primary"><AppIcon name="check" :size="30" /></span>
      <h1 class="mt-6 text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">{{ message[0] }}</h1>
      <p class="mx-auto mt-3 max-w-sm leading-6 text-white/75">{{ message[1] }}</p>
      <div class="mt-8 space-y-3">
        <a v-if="support.phone" :href="getPhoneLink(support.phone)" class="flex h-12 items-center justify-center gap-3 rounded-xl bg-accent font-bold text-primary"><AppIcon name="phone" />Call us</a>
        <a v-if="support.whatsapp" :href="getWhatsappLink(support.whatsapp)" target="_blank" rel="noopener" class="flex h-12 items-center justify-center gap-3 rounded-xl border border-white/25 font-bold"><AppIcon name="message" />WhatsApp us</a>
        <router-link to="/" class="block pt-2 text-center text-sm font-bold underline underline-offset-4" @click="reset()">Back to the start</router-link>
      </div>
    </div>
  </StepShell>
</template>
