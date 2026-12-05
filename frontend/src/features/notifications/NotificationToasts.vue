<script setup lang="ts">
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useNotificationRealtime } from "@/data/useNotificationRealtime";
import { markNotificationRead } from "@/data/useNotifications";
import type { CustomerNotification } from "@/types";
import { getKind, getRelativeTime } from "./notificationList";

// Desktop only (spec 049 Decision 5, the mockup's NotificationToasts): a notification that arrives while the portal is
// open slides in at the top right. A phone has the bell's count and the push.
const router = useRouter();
const { toasts, dismissToast } = useNotificationRealtime();

function open(notification: CustomerNotification) {
  dismissToast(notification.id);
  void markNotificationRead(notification.id);
  void router.push(notification.link);
}
</script>

<template>
  <div class="pointer-events-none fixed top-5 right-5 z-50 hidden w-96 flex-col gap-3 md:flex" aria-live="polite">
    <TransitionGroup name="slide">
      <div v-for="n in toasts" :key="n.id" class="pointer-events-auto relative" data-testid="notification-toast">
        <button type="button" class="flex w-full items-start gap-3 rounded-2xl border border-primary/10 bg-white p-4 pr-12 text-left shadow-xl transition hover:-translate-y-0.5" data-testid="notification-toast-action" @click="open(n)">
          <span class="grid size-10 shrink-0 place-items-center rounded-xl" :class="getKind(n.kind).tone"><AppIcon :name="getKind(n.kind).icon" :size="19" /></span>
          <span class="min-w-0">
            <span class="block font-extrabold text-primary">{{ n.title }}</span>
            <span class="mt-0.5 line-clamp-2 block text-sm leading-5 text-stone-600">{{ n.body }}</span>
            <span class="mt-2 flex items-center gap-3 text-xs font-bold text-primary/50">{{ getRelativeTime(n.createdAt, new Date()) }}<span class="text-primary underline decoration-accent decoration-2 underline-offset-2">{{ getKind(n.kind).action }}</span></span>
          </span>
        </button>
        <button type="button" class="absolute top-2 right-2 grid size-9 place-items-center rounded-full text-stone-400 hover:bg-stone-100" aria-label="Dismiss notification" @click="dismissToast(n.id)"><AppIcon name="close" :size="16" /></button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.slide-enter-active, .slide-leave-active { transition: transform 0.4s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.3s ease; }
.slide-enter-from, .slide-leave-to { opacity: 0; transform: translateX(120%); }
.slide-move { transition: transform 0.3s ease; }
@media (prefers-reduced-motion: reduce) {
  .slide-enter-active, .slide-leave-active, .slide-move { transition: opacity 0.2s ease; }
  .slide-enter-from, .slide-leave-to { transform: none; }
}
</style>
