<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { useNotifications } from "@/data/useNotifications";

// The bell with the unread count (spec 044). Both the phone's Home header and the desktop side menu open the
// notifications page (spec 049 Decision 1).
const props = defineProps<{ variant: "header" | "sidebar"; isCurrent?: boolean }>();
const notifications = useNotifications();
const unread = computed(() => notifications.data?.unread ?? 0);
const label = computed(() => (unread.value ? `Notifications, ${unread.value} new` : "Notifications"));
const countText = computed(() => (unread.value > 9 ? "9+" : String(unread.value)));

// A customer coming back to the app sees what arrived meanwhile
const reload = () => document.visibilityState === "visible" && notifications.reload();
onMounted(() => document.addEventListener("visibilitychange", reload));
onBeforeUnmount(() => document.removeEventListener("visibilitychange", reload));
</script>

<template>
  <router-link
    v-if="props.variant === 'header'"
    to="/portal/notifications"
    class="relative grid size-11 place-items-center rounded-full bg-white text-primary shadow-sm ring-1 ring-primary/8"
    :aria-label="label"
    data-testid="notification-bell"
  >
    <AppIcon name="bell" :size="20" />
    <span v-if="unread" class="absolute -top-1 -right-1 grid h-5 min-w-5 place-items-center rounded-full bg-accent px-1 text-[11px] font-extrabold text-primary ring-2 ring-page">{{ countText }}</span>
  </router-link>
  <router-link
    v-else
    to="/portal/notifications"
    class="flex min-h-12 w-full items-center gap-3 rounded-2xl px-4 text-sm font-bold transition hover:bg-white/8 hover:text-white"
    :class="isCurrent ? 'bg-white/12 text-white' : 'text-white/60'"
    :aria-label="label"
    :aria-current="isCurrent ? 'page' : undefined"
    data-testid="notification-bell"
  >
    <AppIcon name="bell" :size="20" />
    Notifications
    <span v-if="unread" class="ml-auto grid h-5 min-w-5 place-items-center rounded-full bg-accent px-1.5 text-[11px] font-extrabold text-primary">{{ countText }}</span>
  </router-link>
</template>
