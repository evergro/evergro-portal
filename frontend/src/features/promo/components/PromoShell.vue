<script setup lang="ts">
import { offerStep } from "../usePromoFlow";
import SupportMenu from "./SupportMenu.vue";
import BrandLogo from "@/components/BrandLogo.vue";

defineProps<{ dark?: boolean; step?: number; steps?: number; appOnMobile?: boolean }>();
</script>

<template>
  <div class="min-h-dvh" :class="dark ? 'bg-primary' : ''">
    <header class="safe-top relative z-20" :class="[dark ? '' : 'border-b border-primary/8 bg-white/85 backdrop-blur-xl', appOnMobile ? 'max-md:hidden' : '']">
      <div class="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 md:h-20 md:px-8">
        <router-link :to="offerStep()" aria-label="Evergro home"><BrandLogo :on="dark ? 'dark' : 'light'" /></router-link>
        <SupportMenu :dark="dark" />
      </div>
      <div v-if="step && steps" class="mx-auto flex max-w-6xl gap-1.5 px-4 pb-3 md:px-8">
        <span v-for="n in steps" :key="n" class="h-1 flex-1 rounded-full transition-colors" :class="n <= step ? 'bg-primary' : 'bg-primary/12'" />
      </div>
    </header>
    <slot />
  </div>
</template>
