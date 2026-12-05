<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import { markAllNotificationsRead, markNotificationRead, useNotifications } from "@/data/useNotifications";
import type { CustomerNotification } from "@/types";
import { CATEGORIES, filterNotifications, getKind, getRelativeTime, groupNotifications } from "./notificationList";

// The notifications page (spec 049), from the owner's mockup source (NotificationsView.vue) on the real Notification Log: the unread line, chips kept in the address, Today and
// Earlier, and an action under each row that opens the screen that settles it
const route = useRoute();
const router = useRouter();
const notifications = useNotifications();
const now = new Date();
const category = computed(() => (typeof route.query.kind === "string" ? route.query.kind : "all"));
const items = computed(() => filterNotifications(notifications.data?.items ?? [], category.value));
const groups = computed(() => groupNotifications(items.value, now));
const unread = computed(() => notifications.data?.unread ?? 0);

function choose(id: string) {
  void router.replace({ query: id === "all" ? {} : { kind: id } });
}

function open(item: CustomerNotification) {
  void markNotificationRead(item.id);
  void router.push(item.link);
}
</script>

<template>
  <AsyncState :resource="notifications">
    <div class="flex min-h-11 items-center justify-between gap-3">
      <p class="text-sm font-bold text-primary/55" data-testid="notifications-new">{{ unread ? `${unread} unread` : "You're all caught up" }}</p>
      <div class="flex items-center gap-1">
        <button
          v-if="unread"
          type="button"
          class="min-h-11 rounded-xl px-3 text-sm font-extrabold text-primary hover:bg-primary-soft"
          data-testid="notifications-mark-all"
          @click="markAllNotificationsRead"
        >Mark all read</button>
        <router-link to="/portal/account/notifications" class="grid size-11 place-items-center rounded-xl text-primary hover:bg-primary-soft" aria-label="Notification settings" data-testid="notifications-settings"><AppIcon name="edit" :size="18" /></router-link>
      </div>
    </div>

    <div class="no-scrollbar -mx-4 mt-2 flex gap-2 overflow-x-auto px-4 pb-1 md:mx-0 md:flex-wrap md:px-0" role="tablist" aria-label="Filter notifications">
      <button
        v-for="chip in CATEGORIES"
        :key="chip.id"
        type="button"
        role="tab"
        :aria-selected="category === chip.id"
        class="min-h-11 shrink-0 rounded-full border px-4 text-sm font-bold transition"
        :class="category === chip.id ? 'border-primary bg-primary text-white' : 'border-primary/12 bg-white text-primary hover:bg-primary-soft'"
        :data-testid="`notifications-chip-${chip.id}`"
        @click="choose(chip.id)"
      >{{ chip.label }}</button>
    </div>

    <div v-if="!groups.length" class="py-14 text-center" data-testid="notifications-empty">
      <span class="mx-auto grid size-14 place-items-center rounded-2xl bg-primary-soft text-primary"><AppIcon name="bell" /></span>
      <p class="mt-4 font-extrabold text-primary">Nothing here yet</p>
      <p class="mt-1 text-sm text-stone-500">We will let you know when something happens.</p>
    </div>

    <section v-for="group in groups" :key="group.label" class="mt-6">
      <h2 class="px-1 text-xs font-extrabold tracking-[0.16em] text-primary/45 uppercase">{{ group.label }}</h2>
      <ul class="mt-2 divide-y divide-primary/7 overflow-hidden rounded-3xl bg-white shadow-sm ring-1 ring-primary/8">
        <li v-for="item in group.items" :key="item.id">
          <button
            type="button"
            class="flex min-h-20 w-full items-start gap-3.5 px-4 py-4 text-left transition hover:bg-primary-soft/50 md:gap-4 md:px-5"
            :class="item.isRead ? '' : 'bg-accent-soft'"
            :data-testid="`notification-${item.id}`"
            :data-read="item.isRead"
            :aria-label="`${item.title}. ${item.body}`"
            @click="open(item)"
          >
            <span class="grid size-11 shrink-0 place-items-center rounded-2xl" :class="getKind(item.kind).tone">
              <AppIcon :name="getKind(item.kind).icon" :size="20" />
            </span>
            <span class="min-w-0 flex-1">
              <span class="flex items-start justify-between gap-3">
                <span class="text-primary" :class="item.isRead ? 'font-bold' : 'font-extrabold'">{{ item.title }}</span>
                <span class="flex shrink-0 items-center gap-2 pt-0.5 text-xs font-semibold text-primary/45">{{ getRelativeTime(item.createdAt, now) }}<span v-if="!item.isRead" class="size-2.5 rounded-full bg-primary" aria-label="Unread" /></span>
              </span>
              <span class="mt-0.5 line-clamp-2 block text-sm leading-6 text-stone-600">{{ item.body }}</span>
              <span class="mt-2 inline-flex items-center gap-1 text-sm font-bold text-primary" :data-testid="`notification-action-${item.id}`">{{ getKind(item.kind).action }}<AppIcon name="chevron" :size="15" /></span>
            </span>
          </button>
        </li>
      </ul>
    </section>
  </AsyncState>
</template>
