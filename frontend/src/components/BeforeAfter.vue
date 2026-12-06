<script setup lang="ts">
import { reactive, watch } from "vue";

const props = withDefaults(defineProps<{ before: string; after: string; beforeAlt?: string; afterAlt?: string; lazy?: boolean }>(), {
  beforeAlt: "Garden before the service",
  afterAlt: "Garden after the service",
  lazy: false,
});

type PhotoState = "loading" | "loaded" | "failed";

// Private photos come through a permission check and can take a moment, so each one pulses until it has loaded.
// A photo that fails stops pulsing and leaves the grey box, so it never looks like it is still coming
const state = reactive<Record<"before" | "after", PhotoState>>({ before: "loading", after: "loading" });
watch(
  () => [props.before, props.after],
  () => Object.assign(state, { before: "loading", after: "loading" }),
);
</script>

<template>
  <div class="grid grid-cols-2 gap-2 overflow-hidden rounded-2xl">
    <figure class="relative m-0 overflow-hidden bg-stone-100" :class="{ 'animate-pulse': state.before === 'loading' }" :aria-busy="state.before === 'loading'">
      <img :src="before" :alt="beforeAlt" :loading="lazy ? 'lazy' : undefined" decoding="async" width="480" height="320" class="h-36 w-full object-cover transition-opacity duration-300 md:h-48" :class="state.before === 'loaded' ? 'opacity-100' : 'opacity-0'" @load="state.before = 'loaded'" @error="state.before = 'failed'" />
      <figcaption class="absolute bottom-2 left-2 rounded-full bg-white/90 px-2.5 py-1 text-xs font-bold text-primary">Before</figcaption>
    </figure>
    <figure class="relative m-0 overflow-hidden bg-stone-100" :class="{ 'animate-pulse': state.after === 'loading' }" :aria-busy="state.after === 'loading'">
      <img :src="after" :alt="afterAlt" :loading="lazy ? 'lazy' : undefined" decoding="async" width="480" height="320" class="h-36 w-full object-cover transition-opacity duration-300 md:h-48" :class="state.after === 'loaded' ? 'opacity-100' : 'opacity-0'" @load="state.after = 'loaded'" @error="state.after = 'failed'" />
      <figcaption class="absolute bottom-2 left-2 rounded-full bg-primary px-2.5 py-1 text-xs font-bold text-white">After</figcaption>
    </figure>
  </div>
</template>
