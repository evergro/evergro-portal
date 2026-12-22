<script setup lang="ts">
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import type { HomeData } from "@/types";
import { isPromptSnoozed, snoozePrompt } from "./cardPrompt";

// The server says who is asked (spec 071). It locks nothing
defineProps<{ prompt: HomeData["cardPrompt"] }>();
const isHidden = ref(isPromptSnoozed());

function notNow() {
  isHidden.value = true;
  snoozePrompt();
}
</script>

<template>
  <AppCard v-if="prompt && !isHidden" data-testid="save-card-prompt" class="mb-5">
    <div class="flex items-start gap-3">
      <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-accent-soft text-primary"><AppIcon name="card" :size="20" /></span>
      <div class="min-w-0">
        <p class="font-extrabold text-primary">Save your card</p>
        <p class="mt-1 text-sm leading-6 text-primary/70">Save a card and we collect your plan payment {{ prompt.hasBillingDay ? "on your billing day" : "when it is due" }}, so you never have to remember it. A small card check saves it, and it comes off your next invoice.</p>
      </div>
    </div>
    <div class="mt-4 flex flex-col gap-3 sm:flex-row">
      <router-link to="/portal/account/payments/card" class="block" data-testid="save-card">
        <AppButton>Save my card</AppButton>
      </router-link>
      <AppButton variant="secondary" data-testid="save-card-not-now" @click="notNow">Not now</AppButton>
    </div>
  </AppCard>
</template>
