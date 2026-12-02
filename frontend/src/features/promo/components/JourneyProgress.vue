<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from "vue";

// The one slim progress bar of the journey. It remembers where it was, so a new step starts from there and slides on.
let lastProgress = 0;
const props = defineProps<{ progress: number }>();
const shown = ref(lastProgress);

function move(value: number) {
  shown.value = value;
  lastProgress = value;
}
onMounted(() => nextTick(() => requestAnimationFrame(() => move(props.progress))));
watch(() => props.progress, move);
</script>

<template>
  <div class="h-1 w-full overflow-hidden rounded-full bg-white/20" role="progressbar" aria-label="Your progress" :aria-valuenow="Math.round(progress * 100)" aria-valuemin="0" aria-valuemax="100" data-testid="journey-progress">
    <span class="block h-full rounded-full bg-accent transition-[width] duration-700 ease-out motion-reduce:transition-none" :style="{ width: `${Math.max(shown, 0.04) * 100}%` }" />
  </div>
</template>
