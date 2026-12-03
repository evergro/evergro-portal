<script setup lang="ts">
import { ref, watch } from "vue";
import { useRoute } from "vue-router";
import NotificationBell from "@/features/notifications/NotificationBell.vue";
import NotificationPanel from "@/features/notifications/NotificationPanel.vue";
import { getActiveTab, tabs } from "@/config/navigation";
import AccountMenu from "./AccountMenu.vue";
import AppIcon from "./AppIcon.vue";
import BrandLogo from "@/components/BrandLogo.vue";

const route = useRoute();
// The notification panel slides out beside this menu (spec 044); opening any screen closes it
const isPanelOpen = ref(false);
watch(() => route.fullPath, () => (isPanelOpen.value = false));
</script>

<template>
  <aside class="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col bg-primary p-5 text-white md:flex">
    <div class="flex items-center gap-3 px-2 py-5">
      <div class="min-w-0">
        <BrandLogo />
        <p class="mt-2 text-xs leading-none text-white/55">Customer portal</p>
      </div>
    </div>
    <nav class="mt-8 space-y-2">
      <router-link
        v-for="tab in tabs"
        :key="tab.to"
        :to="tab.to"
        class="flex min-h-12 items-center gap-3 rounded-2xl px-4 text-sm font-bold transition hover:bg-white/8 hover:text-white"
        :class="getActiveTab(route.path) === tab.to ? 'bg-white/12 text-white' : 'text-white/60'"
        :aria-current="getActiveTab(route.path) === tab.to ? 'page' : undefined"
      >
        <AppIcon :name="tab.icon" :size="20" />
        {{ tab.label }}
        <span class="ml-auto size-2 rounded-full bg-accent" :class="getActiveTab(route.path) === tab.to ? 'opacity-100' : 'opacity-0'" />
      </router-link>
      <NotificationBell variant="sidebar" :is-open="isPanelOpen" @toggle="isPanelOpen = !isPanelOpen" />
    </nav>
    <div class="mt-auto">
      <AccountMenu variant="sidebar" />
    </div>
  </aside>
  <NotificationPanel :is-open="isPanelOpen" @close="isPanelOpen = false" />
</template>
