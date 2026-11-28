<script setup lang="ts">
import { useSwitching } from "@/data/useSwitching";

const { switchingTo } = useSwitching();
</script>

<template>
  <div
    v-if="switchingTo"
    role="status"
    class="fixed inset-0 z-50 grid place-items-center bg-primary px-6 text-center text-white"
  >
    <div class="space-y-4">
      <span class="mx-auto block size-10 animate-spin rounded-full border-4 border-white/25 border-t-accent" aria-hidden="true" />
      <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Switching customer</p>
      <p class="text-2xl font-black tracking-tight">{{ switchingTo }}</p>
    </div>
  </div>
</template>
