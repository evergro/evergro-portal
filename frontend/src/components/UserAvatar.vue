<script setup lang="ts">
import { Avatar } from "frappe-ui";

defineProps<{ avatar: string; image?: string | null }>();
</script>

<template>
  <!-- frappe-ui's Avatar shows the photo and falls back to the initials when there is none or it fails to load.
       It puts a slot in a fixed 16 to 20 px box, so two letters overflow it and sit off centre. The utilities below
       let that box fit the letters and give the fallback the Evergro look. -->
  <Avatar
    :image="image ?? undefined"
    :label="avatar"
    shape="circle"
    class="[&>div]:!bg-primary [&>div]:!text-white [&>div]:font-bold [&>div>div]:!h-auto [&>div>div]:!w-auto [&>div>div]:leading-none"
  >
    <template #default>{{ avatar }}</template>
  </Avatar>
</template>
