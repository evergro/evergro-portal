<script setup lang="ts">
import AppButton from "@/components/AppButton.vue";
</script>

<template>
  <div class="mx-auto flex max-w-md flex-1 flex-col items-center justify-center gap-4 px-6 py-16 text-center">
    <p class="text-xs font-extrabold tracking-[0.16em] text-primary/50 uppercase">404</p>
    <h1 class="text-3xl font-black tracking-tight text-primary">We can't find that page</h1>
    <p class="text-sm text-stone-500">The link may be old, or the address was typed wrong.</p>
    <router-link to="/portal" class="w-full"><AppButton>Go to Home</AppButton></router-link>
  </div>
</template>
