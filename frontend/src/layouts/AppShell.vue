<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import BottomTabBar from "@/components/BottomTabBar.vue";
import MemberPromoPopup from "@/features/promo/components/MemberPromoPopup.vue";
import PageHeader from "@/components/PageHeader.vue";
import SideNav from "@/components/SideNav.vue";
import NotLinkedScreen from "@/components/NotLinkedScreen.vue";
import SwitchingScreen from "@/components/SwitchingScreen.vue";
import ToastMessage from "@/components/ToastMessage.vue";

const route = useRoute();
const router = useRouter();
const toast = ref("");
const showTabs = computed(() => !route.meta.hideTabs);
// Public flows (promo onboarding) render without portal chrome.
const bare = computed(() => Boolean(route.meta.bare));

function claimed(message: string) {
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2600);
}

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
    <MemberPromoPopup v-if="route.path === '/portal'" @claimed="claimed" />
    <ToastMessage :message="toast" />
    <SwitchingScreen />
    <NotLinkedScreen />
  </div>
</template>
