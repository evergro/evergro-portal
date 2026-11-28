<script setup lang="ts">
import { Avatar } from "frappe-ui";

defineProps<{ avatar: string; image?: string | null }>();
</script>

<template>
  <!-- frappe-ui's Avatar shows the photo and falls back to the initials when there is none or it fails to load.
       The utilities below give that fallback the Evergro look. -->
  <Avatar
    :image="image ?? undefined"
    :label="avatar"
    shape="circle"
    class="[&>div]:!bg-primary [&>div]:!text-white [&>div]:font-bold"
  >
    <template #default>{{ avatar }}</template>
  </Avatar>
</template>
