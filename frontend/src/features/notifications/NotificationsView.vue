<script setup lang="ts">
import { onMounted } from "vue";
import { useNotifications } from "@/data/useNotifications";
import NotificationList from "./NotificationList.vue";

// /portal/notifications on both widths (spec 049 Decision 1): its own address, so Back and a refresh keep the place
onMounted(() => useNotifications().reload());
</script>

<template>
  <div class="mx-auto w-full max-w-3xl px-4 pt-5 md:px-8 md:pt-10" data-testid="notifications-page">
    <NotificationList />
  </div>
</template>
