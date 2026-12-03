<script setup lang="ts">
// Mobile: content sits at the bottom of the screen (thumb zone) when it is
// shorter than the viewport. Desktop: normal top-aligned flow.
// alignTop: a screen with several cards (Payments) reads from the top on a phone too, with no empty band above it.
withDefaults(defineProps<{ maxWidth?: string; alignTop?: boolean }>(), { maxWidth: "max-w-xl", alignTop: false });
</script>

<template>
  <div class="mx-auto flex w-full flex-1 flex-col px-4 pt-6 md:block md:px-8 md:pt-10" :class="maxWidth">
    <slot name="top" />
    <div class="md:mt-0 md:pt-0" :class="alignTop ? 'pt-0' : 'mt-auto pt-6'"><slot /></div>
  </div>
</template>
