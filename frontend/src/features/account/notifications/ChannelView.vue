<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { onBeforeRouteLeave } from "vue-router";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AsyncState from "@/components/AsyncState.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import ToggleSwitch from "@/components/ToggleSwitch.vue";
import { useNotificationSettings, useSaveNotificationSettings } from "@/data/useNotificationSettings";
import type { NotificationSettings } from "@/types";

const props = defineProps<{ channel: string }>();
const channelKey = () => props.channel.toLowerCase();
const saved = useNotificationSettings(channelKey);
const save = useSaveNotificationSettings();
const settings = ref<NotificationSettings>();
const toast = ref("");
const leaveOpen = ref(false);
let resolveLeave: (leave: boolean) => void = () => {};

const labels: { key: keyof NotificationSettings; label: string }[] = [
  { key: "reminders", label: "Visit reminders" },
  { key: "completed", label: "Visit completed" },
  { key: "invoices", label: "Payment receipts and reminders" },
  { key: "promotions", label: "Promotions" },
  { key: "referrals", label: "Referral updates" },
];

// The switches are a copy, so nothing is saved until the customer presses Save
watch(
  () => saved.data,
  (data) => (settings.value = data ? { ...data } : undefined),
  { immediate: true },
);
watch(channelKey, () => saved.reload());

const isDirty = computed(
  () => !!settings.value && !!saved.data && labels.some(({ key }) => settings.value![key] !== saved.data![key]),
);

async function submit() {
  if (!settings.value) return;
  try {
    await save.submit({ channel: channelKey(), settings: settings.value });
  } catch {
    toast.value = "We could not save. Please try again.";
    window.setTimeout(() => (toast.value = ""), 2000);
    return;
  }
  await saved.reload();
  toast.value = "Preference saved";
  window.setTimeout(() => (toast.value = ""), 2000);
}

onBeforeRouteLeave(() => {
  if (!isDirty.value) return true;
  leaveOpen.value = true;
  return new Promise<boolean>((resolve) => (resolveLeave = resolve));
});

function answerLeave(leave: boolean) {
  leaveOpen.value = false;
  resolveLeave(leave);
}

// A refresh or a closed tab cannot use our dialog, so the browser asks
function warnBeforeUnload(event: BeforeUnloadEvent) {
  if (isDirty.value) event.preventDefault();
}
onMounted(() => window.addEventListener("beforeunload", warnBeforeUnload));
onBeforeUnmount(() => window.removeEventListener("beforeunload", warnBeforeUnload));
</script>

<template>
  <ThumbPage>
    <p class="mb-4 text-sm leading-6 text-stone-500">Choose which updates you’d like to receive {{ channel === "Push" ? "as push notifications" : `by ${channel}` }}.</p>
    <AsyncState :resource="saved">
      <form v-if="settings" @submit.prevent="submit">
        <AppCard class="!py-1">
          <ToggleSwitch v-for="item in labels" :key="item.key" v-model="settings[item.key]" :label="item.label" />
        </AppCard>
        <div class="sticky bottom-0 mt-6 bg-[#f7f9f7]/90 py-4 backdrop-blur md:static md:bg-transparent">
          <AppButton type="submit" data-testid="notifications-save" :disabled="save.loading || !isDirty">
            {{ save.loading ? "Saving…" : "Save changes" }}
          </AppButton>
        </div>
      </form>
    </AsyncState>
    <ConfirmDialog
      :open="leaveOpen"
      title="Leave without saving?"
      message="Your changes to these notifications will be lost."
      confirm-label="Leave"
      cancel-label="Keep editing"
      @close="answerLeave(false)"
      @confirm="answerLeave(true)"
    />
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
