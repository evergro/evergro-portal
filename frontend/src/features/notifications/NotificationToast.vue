<script setup lang="ts">
import { onBeforeUnmount, watch } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useNotificationRealtime } from "@/data/useNotificationRealtime";
import { markNotificationRead } from "@/data/useNotifications";
import { getKind } from "./notificationList";

// A new notification while the portal is open on a desktop (spec 049 Decision 5): top right, gone after 8 seconds.
// A phone only updates the bell's count, so the toast is hidden below md.
const SHOWN_MS = 8000;
const router = useRouter();
const { arrived, dismiss } = useNotificationRealtime();
let timer = 0;

watch(arrived, (item) => {
  window.clearTimeout(timer);
  if (item) timer = window.setTimeout(dismiss, SHOWN_MS);
});
onBeforeUnmount(() => window.clearTimeout(timer));

function open() {
  if (!arrived.value) return;
  const { id, link } = arrived.value;
  dismiss();
  void markNotificationRead(id);
  void router.push(link);
}
</script>

<template>
  <Transition enter-from-class="translate-x-6 opacity-0" leave-to-class="opacity-0" enter-active-class="transition duration-300 ease-out motion-reduce:transition-none" leave-active-class="transition duration-200">
    <div
      v-if="arrived"
      class="fixed top-5 right-5 z-50 hidden w-[22rem] gap-3 rounded-2xl bg-white p-4 shadow-xl ring-1 ring-primary/8 md:flex"
      role="status"
      aria-live="polite"
      data-testid="notification-toast"
    >
      <span class="grid size-10 shrink-0 place-items-center rounded-xl" :class="getKind(arrived.kind).tone"><AppIcon :name="getKind(arrived.kind).icon" :size="18" /></span>
      <div class="min-w-0 flex-1">
        <p class="pr-6 font-extrabold text-primary">{{ arrived.title }}</p>
        <p class="mt-0.5 line-clamp-2 text-sm leading-5 text-primary/65">{{ arrived.body }}</p>
        <p class="mt-2 flex items-center gap-3 text-xs">
          <span class="font-bold text-primary/45">Just now</span>
          <button type="button" class="font-extrabold text-primary underline decoration-accent decoration-2 underline-offset-4" data-testid="notification-toast-action" @click="open">{{ getKind(arrived.kind).action }}</button>
        </p>
      </div>
      <button type="button" class="absolute top-2 right-2 grid size-8 place-items-center rounded-lg text-primary/50 hover:bg-primary-soft" aria-label="Close" @click="dismiss"><AppIcon name="close" :size="14" /></button>
    </div>
  </Transition>
</template>
