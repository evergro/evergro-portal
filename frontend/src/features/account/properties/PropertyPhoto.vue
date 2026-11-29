<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";

defineProps<{ photo: string | null; address: string }>();
</script>

<template>
  <img v-if="photo" :src="photo" :alt="`Garden at ${address}`" class="w-full object-cover" />
  <div v-else class="grid w-full place-items-center bg-primary-soft text-primary/40" role="img" :aria-label="`No photo of ${address} yet`">
    <AppIcon name="leaf" :size="36" />
  </div>
</template>
