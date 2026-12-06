<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";
import { formatRand } from "@/data/useOfferFlow";

// A total that moves when a choice changes it (spec 052): it counts to the new amount, green on the way up and red on
// the way down, then takes its own colour again. The first amount shows at once, and so does every change with reduced
// motion. Every total in the portal uses this one component.
const props = withDefaults(defineProps<{ amount: number; format?: (amount: number) => string; onDark?: boolean }>(), { format: (amount: number) => formatRand(amount) });

const DURATION_MS = 600;
const shown = ref(props.amount);
const direction = ref<"up" | "down" | "">("");
let frame = 0;

function finish(amount: number) {
  shown.value = amount;
  direction.value = "";
}

function countTo(target: number) {
  window.cancelAnimationFrame(frame);
  const from = shown.value;
  if (target === from || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return finish(target);
  direction.value = target > from ? "up" : "down";
  // Cents show on the way only when an end has them, so a whole price does not flicker with decimals
  const scale = Number.isInteger(from) && Number.isInteger(target) ? 1 : 100;
  let start = 0;
  const step = (now: number) => {
    start ||= now;
    const part = Math.min((now - start) / DURATION_MS, 1);
    if (part === 1) return finish(target);
    shown.value = Math.round((from + (target - from) * (1 - (1 - part) ** 3)) * scale) / scale;
    frame = window.requestAnimationFrame(step);
  };
  frame = window.requestAnimationFrame(step);
}

watch(() => props.amount, countTo);
onBeforeUnmount(() => window.cancelAnimationFrame(frame));
</script>

<template>
  <span class="tabular-nums transition-colors duration-300 motion-reduce:transition-none" :class="direction === 'up' ? (onDark ? 'text-emerald-300' : 'text-emerald-600') : direction === 'down' ? (onDark ? 'text-red-300' : 'text-red-600') : ''" :data-moving="direction || undefined">{{ format(shown) }}</span>
</template>
