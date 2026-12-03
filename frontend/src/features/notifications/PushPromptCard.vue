<script setup lang="ts">
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import { usePushStatus } from "@/data/usePush";
import { isStandalone } from "@/features/install/install";
import { getPushEnvironment, isPushPromptShown, turnOnPush } from "./push";

// Turn on notifications (spec 044 Decision 8): asked once, on Home, only in the installed app. The browser's own
// question comes only after the tap. Dismissing it is kept on this phone.
const DISMISSED_KEY = "evergro-push-prompt-dismissed";

function isDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISSED_KEY) === "1";
  } catch {
    return false;
  }
}

const isShown = ref(isPushPromptShown(getPushEnvironment(isStandalone()), isDismissed()));
const status = usePushStatus(() => null);
const isBusy = ref(false);
const message = ref("");
if (isShown.value) void status.fetch();

function close() {
  isShown.value = false;
  try {
    localStorage.setItem(DISMISSED_KEY, "1");
  } catch {
    // A private window may refuse storage; the card then shows again next time
  }
}

async function turnOn() {
  if (!status.data) return;
  isBusy.value = true;
  try {
    if (await turnOnPush(status.data.publicKey)) close();
    else message.value = "Your phone said no. You can turn them on later in Account, Notification settings.";
  } catch {
    message.value = "We could not turn them on. Please try again.";
  } finally {
    isBusy.value = false;
  }
}
</script>

<template>
  <AppCard v-if="isShown" data-testid="push-prompt" class="mb-5">
    <div class="flex items-start gap-3">
      <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-accent-soft text-primary"><AppIcon name="bell" :size="20" /></span>
      <div class="flex-1">
        <p class="font-extrabold text-primary">Know when the crew is coming</p>
        <p class="mt-1 text-sm leading-6 text-primary/70">Turn on notifications for the day before a visit, when it's done and when an invoice is ready. You choose which in Notification settings.</p>
      </div>
      <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-primary-soft text-primary" aria-label="Dismiss" data-testid="push-prompt-dismiss" @click="close"><AppIcon name="close" :size="18" /></button>
    </div>
    <p v-if="message" class="mt-3 text-sm text-primary/80" role="status">{{ message }}</p>
    <AppButton class="mt-4" data-testid="push-prompt-turn-on" :disabled="isBusy || !status.data" @click="turnOn">{{ isBusy ? "Turning on…" : "Turn on notifications" }}</AppButton>
  </AppCard>
</template>
