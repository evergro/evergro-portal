<script setup lang="ts">
import { onMounted } from "vue";
import { useNotifications } from "@/data/useNotifications";
import NotificationList from "./NotificationList.vue";

// /portal/notifications: the bell's list as its own screen, so a phone's Back and a refresh keep the place
onMounted(() => useNotifications().reload());
</script>

<template>
  <div class="mx-auto w-full max-w-xl px-4 pt-4 md:px-8 md:pt-8" data-testid="notifications-page">
    <NotificationList />
  </div>
</template>
