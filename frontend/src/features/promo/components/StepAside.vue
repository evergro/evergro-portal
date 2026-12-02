<script setup lang="ts">
import AppIcon from "@/components/AppIcon.vue";

// Desktop only, beside the question or the form: a picture that backs it up, or the promises that make it safe to answer
defineProps<{ image?: string | null }>();
const promises = ["Photos after every visit", "Insured crew, same crew every week", "No contract, cancel any time"];
</script>

<template>
  <aside class="hidden md:block" data-testid="step-aside">
    <img v-if="image" :src="image" alt="" class="max-h-[60dvh] w-full rounded-[2rem] object-cover" />
    <ul v-else class="space-y-4 rounded-[2rem] border border-white/12 bg-white/6 p-8">
      <li v-for="line in promises" :key="line" class="flex items-center gap-4 text-xl font-black"><span class="grid size-10 shrink-0 place-items-center rounded-full bg-accent text-primary"><AppIcon name="check" :size="18" /></span>{{ line }}</li>
    </ul>
  </aside>
</template>
