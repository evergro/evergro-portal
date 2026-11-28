<script setup lang="ts">
import { isNotLinkedToCustomer, logout } from "@/config/session";
import AppButton from "./AppButton.vue";
</script>

<template>
  <div v-if="isNotLinkedToCustomer" role="alert" class="fixed inset-0 z-50 grid place-items-center bg-primary px-6 text-center text-white">
    <div class="w-full max-w-sm space-y-4">
      <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Almost there</p>
      <h1 class="text-2xl font-black tracking-tight">Your login is not linked to a customer account yet</h1>
      <p class="text-sm text-white/70">Please contact Evergro and we will link it for you. Then log in again.</p>
      <AppButton variant="secondary" @click="logout">Log out</AppButton>
    </div>
  </div>
</template>
