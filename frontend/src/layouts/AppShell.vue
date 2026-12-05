<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import BottomTabBar from "@/components/BottomTabBar.vue";
import PageHeader from "@/components/PageHeader.vue";
import SideNav from "@/components/SideNav.vue";
import NotLinkedScreen from "@/components/NotLinkedScreen.vue";
import SwitchingScreen from "@/components/SwitchingScreen.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { markNotificationRead } from "@/data/useNotifications";
import NotificationToasts from "@/features/notifications/NotificationToasts.vue";

const route = useRoute();
const router = useRouter();
const toast = ref("");
const showTabs = computed(() => !route.meta.hideTabs);
// Public flows (promo onboarding) render without portal chrome.
const bare = computed(() => Boolean(route.meta.bare));

// A tapped push opens its screen with ?notification=<id> (spec 044): mark it read, then drop the id from the address
watch(
  () => route.query.notification,
  (id) => {
    if (typeof id !== "string" || bare.value) return;
    void markNotificationRead(id);
    const { notification: _read, ...query } = route.query;
    void router.replace({ path: route.path, query, hash: route.hash });
  },
  { immediate: true },
);

</script>

<template>
  <router-view v-if="bare" />
  <div v-else class="flex min-h-dvh flex-col md:pl-64">
    <SideNav />
    <PageHeader />
    <main
      id="main-content"
      class="flex flex-1 flex-col *:w-full"
      :class="showTabs ? 'safe-top pb-24 md:pb-10' : 'pb-10'"
    >
      <router-view />
    </main>
    <BottomTabBar v-if="showTabs" />
    <ToastMessage :message="toast" />
    <NotificationToasts />
    <SwitchingScreen />
    <NotLinkedScreen />
  </div>
</template>
