<script setup lang="ts">
import { onMounted, ref } from "vue";
import ThumbPage from "@/components/ThumbPage.vue";
import AppCard from "@/components/AppCard.vue";
import ListRow from "@/components/ListRow.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import ToggleSwitch from "@/components/ToggleSwitch.vue";
import { usePushStatus } from "@/data/usePush";
import { isStandalone } from "@/features/install/install";
import {
  PUSH_BLOCK_TEXT,
  getBrowserSubscription,
  getPushBlock,
  getPushEnvironment,
  turnOffPush,
  turnOnPush,
} from "@/features/notifications/push";

// Push on this device (spec 044 Decision 9): the switch subscribes or unsubscribes this browser for this login
const environment = getPushEnvironment(isStandalone());
const block = ref(getPushBlock(environment));
const endpoint = ref<string | null>(null);
const status = usePushStatus(() => endpoint.value);
const isOn = ref(false);
const isBusy = ref(false);
const toast = ref("");

onMounted(async () => {
  if (block.value) return;
  endpoint.value = (await getBrowserSubscription())?.endpoint ?? null;
  await status.fetch();
  isOn.value = Boolean(status.data?.isSubscribed);
});

function say(message: string) {
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2500);
}

async function change(wanted: boolean) {
  isBusy.value = true;
  try {
    if (!wanted) await turnOffPush();
    else if (!(await turnOnPush(status.data!.publicKey))) {
      block.value = getPushBlock(getPushEnvironment(isStandalone()));
      wanted = false;
    }
    isOn.value = wanted;
    say(wanted ? "Push notifications are on" : "Push notifications are off on this device");
  } catch {
    isOn.value = !wanted;
    say("We could not change that. Please try again.");
  } finally {
    isBusy.value = false;
  }
}
</script>

<template>
  <!-- Two cards in the installed app, so it reads from the top as Payments does (spec 040) -->
  <ThumbPage align-top>
    <AppCard class="mb-5 !py-1" data-testid="push-device">
      <ToggleSwitch
        :model-value="isOn"
        label="Push notifications on this device"
        :disabled="Boolean(block) || isBusy || !status.data"
        data-testid="push-device-switch"
        @update:model-value="change"
      />
      <p v-if="block" class="pb-4 text-sm leading-6 text-stone-500" data-testid="push-device-reason">{{ PUSH_BLOCK_TEXT[block] }}</p>
    </AppCard>
    <AppCard class="!py-1">
      <ListRow label="Emails" icon="message" to="/portal/account/notifications/email" />
      <ListRow label="WhatsApp" icon="phone" to="/portal/account/notifications/whatsapp" />
      <ListRow label="Push" icon="bell" description="What this device may tell you" to="/portal/account/notifications/push" />
    </AppCard>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
