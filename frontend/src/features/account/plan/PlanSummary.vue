<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";

// The "what happens" card of the confirm steps: a title and rows that each say one thing
defineProps<{ title: string; rows: string[]; testid?: string }>();
</script>

<template>
  <section class="card-shadow rounded-3xl border border-primary/6 bg-white p-5 md:p-6" :data-testid="testid">
    <p class="text-xl font-extrabold text-primary">{{ title }}</p>
    <ul class="mt-4 space-y-3">
      <li v-for="row in rows" :key="row" class="flex gap-3 text-sm leading-6 text-stone-700">
        <span class="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-primary-soft text-primary"><AppIcon name="check" :size="14" /></span>
        <span>{{ row }}</span>
      </li>
    </ul>
    <slot />
  </section>
</template>
