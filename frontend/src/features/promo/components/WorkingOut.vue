<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { WORKING_OUT_LINES, WORKING_OUT_MS } from "../feedback";
import StepSpinner from "./StepSpinner.vue";

// The moment between Send and the answer (spec 027 Decision 2): the lines tick one by one while the server works.
// With reduced motion the spinner stands still and the lines appear without sliding; the timing stays.
const done = ref(0);
let timer = 0;
onMounted(() => {
  timer = window.setInterval(() => {
    if (done.value < WORKING_OUT_LINES.length - 1) done.value++;
  }, WORKING_OUT_MS / WORKING_OUT_LINES.length);
});
onBeforeUnmount(() => window.clearInterval(timer));
</script>

<template>
  <div class="flex flex-col" role="status" aria-live="polite" data-testid="offer-working-out">
    <h1 class="text-[clamp(1.5rem,4.2dvh,2rem)] leading-[1.1] font-black tracking-tight">One moment…</h1>
    <ul class="mt-6 space-y-4">
      <li v-for="(line, index) in WORKING_OUT_LINES" :key="line" class="flex items-center gap-3 text-lg font-bold transition-opacity duration-300 motion-reduce:transition-none" :class="index <= done ? 'opacity-100' : 'opacity-35'" :data-testid="`offer-working-line-${index}`" :data-done="index < done || undefined">
        <span class="grid size-8 shrink-0 place-items-center rounded-full" :class="index < done ? 'bg-accent text-primary' : 'bg-white/10 text-accent'">
          <AppIcon v-if="index < done" name="check" :size="16" />
          <StepSpinner v-else-if="index === done" />
        </span>
        {{ line }}
      </li>
    </ul>
  </div>
</template>
