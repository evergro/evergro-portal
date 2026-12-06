<script setup lang="ts">
import { computed } from "vue";
import BeforeAfter from "@/components/BeforeAfter.vue";
import type { SharedQuoteLine } from "@/types";

const props = defineProps<{ line: SharedQuoteLine }>();
const pair = computed(() => props.line.beforeAfter);
const detail = computed(() => [props.line.name, pair.value?.caption].filter(Boolean).join(". "));
</script>

<template>
  <figure v-if="pair" class="m-0 mt-4" :aria-label="`Before and after: ${line.name}`" data-testid="quote-before-after">
    <BeforeAfter :before="pair.before" :after="pair.after" :before-alt="`Before: ${detail}`" :after-alt="`After: ${detail}`" lazy />
    <figcaption v-if="pair.caption" class="mt-2 text-sm leading-5 text-stone-500">{{ pair.caption }}</figcaption>
  </figure>
</template>
