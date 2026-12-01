<script setup lang="ts">
import logoIcon from "@/assets/logo-icon.svg";
import wordmarkBlack from "@/assets/logo-wordmark-black.png";
import wordmarkWhite from "@/assets/logo-wordmark-white.png";

// The one place the Evergro logo is drawn: the real icon and wordmark, never a copy of them (a test checks it).
// `on` is the background the logo sits on: the white wordmark on dark, the black one on light.
withDefaults(defineProps<{ on?: "dark" | "light"; iconOnly?: boolean }>(), { on: "dark", iconOnly: false });
</script>

<template>
  <span class="inline-flex items-center gap-2.5" role="img" aria-label="Evergro Landscapers" data-testid="brand-logo">
    <img :src="logoIcon" alt="" class="size-11 shrink-0 rounded-xl ring-1 ring-black/10" />
    <img v-if="!iconOnly" :src="on === 'dark' ? wordmarkWhite : wordmarkBlack" alt="" class="h-6 w-auto" />
  </span>
</template>
