<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import { markAllNotificationsRead, markNotificationRead, useNotifications } from "@/data/useNotifications";
import type { CustomerNotification } from "@/types";
import { getKindStyle, getRelativeTime, groupNotifications } from "./notificationList";

// The list itself (the owner's mockup), shared by the page on a phone and the side panel on a desktop
const emit = defineEmits<{ open: [] }>();
const router = useRouter();
const notifications = useNotifications();
const now = new Date();
const groups = computed(() => groupNotifications(notifications.data?.items ?? [], now));
const unread = computed(() => notifications.data?.unread ?? 0);

function open(item: CustomerNotification) {
  void markNotificationRead(item.id);
  emit("open");
  void router.push(item.link);
}
</script>

<template>
  <AsyncState :resource="notifications">
    <div class="flex min-h-11 items-center justify-between gap-3">
      <span
        class="rounded-full px-3 py-1 text-xs font-extrabold"
        :class="unread ? 'bg-accent text-primary' : 'bg-primary-soft text-primary/60'"
        data-testid="notifications-new"
      >{{ unread ? `${unread} new` : "All read" }}</span>
      <button
        v-if="unread"
        type="button"
        class="min-h-11 rounded-xl px-3 text-sm font-extrabold text-primary hover:bg-primary-soft"
        data-testid="notifications-mark-all"
        @click="markAllNotificationsRead"
      >Mark all read</button>
    </div>

    <div v-if="!groups.length" class="py-14 text-center" data-testid="notifications-empty">
      <span class="mx-auto grid size-14 place-items-center rounded-2xl bg-primary-soft text-primary"><AppIcon name="bell" /></span>
      <p class="mt-4 font-extrabold text-primary">Nothing new yet</p>
      <p class="mt-1 text-sm text-primary/60">We'll tell you here when the crew is coming, when a visit is done and when an invoice is ready.</p>
    </div>

    <section v-for="group in groups" :key="group.label" class="mt-4">
      <h2 class="text-xs font-extrabold tracking-[0.14em] text-primary/45 uppercase">{{ group.label }}</h2>
      <ul class="mt-1 divide-y divide-primary/8">
        <li v-for="item in group.items" :key="item.id">
          <button
            type="button"
            class="flex w-full items-start gap-3 rounded-2xl px-1 py-3 text-left transition hover:bg-primary-soft/60"
            :data-testid="`notification-${item.id}`"
            :data-read="item.isRead"
            @click="open(item)"
          >
            <span class="grid size-11 shrink-0 place-items-center rounded-xl" :class="getKindStyle(item.kind).tone">
              <AppIcon :name="getKindStyle(item.kind).icon" :size="20" />
            </span>
            <span class="min-w-0 flex-1">
              <span class="flex items-start gap-2">
                <span class="min-w-0 flex-1 font-extrabold leading-6 text-primary">{{ item.title }}</span>
                <span v-if="!item.isRead" class="mt-2 size-2 shrink-0 rounded-full bg-primary" aria-label="Unread" />
              </span>
              <span class="mt-0.5 line-clamp-2 block text-sm leading-5 text-primary/65">{{ item.body }}</span>
              <span class="mt-1 block text-xs font-bold text-primary/40">{{ getRelativeTime(item.createdAt, now) }}</span>
            </span>
          </button>
        </li>
      </ul>
    </section>
  </AsyncState>
</template>
