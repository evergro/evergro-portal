<script setup lang="ts">
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { countVisitAndCheck, dismissInstall, getInstallPlatform, isStandalone, showInstallPrompt } from "./install";

// Add Evergro to your home screen (spec 036 Decision 2): Android's own prompt, or Safari's Share steps on an iPhone
const platform = getInstallPlatform(navigator.userAgent, isStandalone());
const isShown = ref(countVisitAndCheck(platform));
const isStepsShown = ref(platform === "iphone");

function close() {
  isShown.value = false;
  dismissInstall();
}

async function add() {
  if (await showInstallPrompt()) close();
  else isStepsShown.value = true;
}
</script>

<template>
  <AppCard v-if="isShown" data-testid="install-card" class="mb-5">
    <div class="flex items-start gap-3">
      <img src="/icons/icon-192.png" alt="" class="size-11 shrink-0 rounded-xl" />
      <div class="flex-1">
        <p class="font-extrabold text-primary">Add Evergro to your home screen</p>
        <p class="mt-1 text-sm leading-6 text-primary/70">Open your visits and invoices in one tap, full screen.</p>
      </div>
      <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-primary-soft text-primary" aria-label="Dismiss" data-testid="install-dismiss" @click="close"><AppIcon name="close" :size="18" /></button>
    </div>
    <ol v-if="isStepsShown && platform === 'iphone'" class="mt-3 list-decimal space-y-1 pl-5 text-sm text-primary/80" data-testid="install-iphone-steps">
      <li>In Safari, tap <strong>Share</strong> at the bottom of the screen.</li>
      <li>Tap <strong>Add to Home Screen</strong>, then <strong>Add</strong>.</li>
    </ol>
    <p v-if="platform === 'iphone'" class="mt-3 text-sm leading-6 text-primary/70" data-testid="install-iphone-push">On an iPhone, notifications from Evergro work only in the app on your home screen.</p>
    <p v-else-if="isStepsShown" class="mt-3 text-sm text-primary/80" data-testid="install-android-steps">In Chrome, tap the <strong>⋮</strong> menu, then <strong>Add to Home screen</strong> or <strong>Install app</strong>.</p>
    <AppButton v-if="platform === 'android' && !isStepsShown" class="mt-4" data-testid="install-add" @click="add">Add to home screen</AppButton>
  </AppCard>
</template>
