<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { usePublicSupport } from "@/data/useSupport";
import PromoShell from "./components/PromoShell.vue";
import { usePromoFlow } from "./usePromoFlow";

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
  <PromoShell>
    <div class="mx-auto flex min-h-[calc(100dvh-6rem)] max-w-lg flex-col px-4 pt-8 pb-4 md:min-h-0 md:pt-16" data-testid="offer-done">
      <div class="my-auto text-center">
        <span class="mx-auto grid size-16 place-items-center rounded-full bg-accent text-primary"><AppIcon name="check" :size="30" /></span>
        <h1 class="mt-6 text-3xl font-black tracking-tight text-primary">{{ message[0] }}</h1>
        <p class="mx-auto mt-3 max-w-sm text-sm leading-6 text-stone-600">{{ message[1] }}</p>
      </div>
      <div class="mt-8 space-y-3">
        <a v-if="support.phone" :href="`tel:${support.phone.replace(/ /g, '')}`" class="flex min-h-14 items-center justify-center gap-3 rounded-2xl border border-primary/15 bg-white px-5 font-bold text-primary"><AppIcon name="phone" />Call {{ support.phone }}</a>
        <router-link to="/" class="block text-center text-sm font-bold text-primary" @click="reset()">Back to the start</router-link>
      </div>
    </div>
  </PromoShell>
</template>
