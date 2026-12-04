<script setup lang="ts">
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import type { EditorState } from "@/services/measure/editor";
import { MEASURE_PALETTE } from "@/services/measure/palette";
import { formatSquareMetres, MEASURE_TYPES, MINIMUM_POINTS, type MeasureType } from "@/services/measure/shapes";

// The tools under the map: what to draw (each type with its running total), each shape's size (tap one to change that
// shape; the map itself carries no size labels, spec 045), Add point, undo, finish, delete and save.
// A bottom sheet with big targets on a phone; a floating bar with the keyboard keys on a laptop.
// isTapToAdd: a mouse can also click corners; a touch screen only uses Add point at the crosshair.
const props = withDefaults(defineProps<{ state: EditorState; isVerified: boolean; isSaving: boolean; isTapToAdd: boolean; types?: MeasureType[] }>(), { types: () => MEASURE_TYPES });
defineEmits<{ type: [type: MeasureType]; add: []; undo: []; finish: []; delete: []; save: []; select: [index: number | null] }>();

const drawing = computed(() => props.state.drawing);
const isSelected = computed(() => props.state.selected !== null);
const noun = computed(() => ({ grass: "grass", paving: "paving", beds: "garden beds" })[props.state.type]);

// The totals include a shape still being drawn once it can close, so the number moves as the customer taps
const getTotal = (type: MeasureType) => props.state.totals[type] + (drawing.value?.isClosable && drawing.value.type === type ? drawing.value.area : 0);

const hint = computed(() => {
  if (props.state.isPinMovable) return props.isTapToAdd ? "Click the map where the pin should go." : "Move the map until the pin is on your house, then tap Done.";
  if (drawing.value?.isClosable) return "Add the first point again, or tap Finish, to close the shape.";
  if (drawing.value) return `Move the map to the next corner and add it. ${MINIMUM_POINTS - drawing.value.points} more to make a shape.`;
  if (isSelected.value) return "Drag a corner to adjust this shape, change its type, or delete it.";
  if (props.state.shapes.length) return `Add points to draw more ${noun.value}, or save. Tap a shape's size below to change it.`;
  return props.isTapToAdd ? `Click each corner of your ${noun.value}. Click the first point again to close it.` : `Move the map so the crosshair sits on a corner of your ${noun.value}, then tap Add point.`;
});

const canSave = computed(() => !props.isSaving && !props.state.isPinMovable && (drawing.value ? drawing.value.isClosable : props.state.shapes.length > 0));
</script>

<template>
  <section
    class="safe-bottom z-10 bg-white px-3 pt-3 shadow-[0_-8px_24px_rgb(0_0_0/0.12)] md:absolute md:bottom-5 md:left-1/2 md:w-[min(56rem,calc(100%-2.5rem))] md:-translate-x-1/2 md:rounded-3xl md:px-5 md:pb-4"
    aria-label="Measuring tools"
    data-testid="measure-toolbar"
  >
    <div class="grid gap-2 md:gap-3" :class="types.length > 2 ? 'grid-cols-3' : 'grid-cols-2'" :role="isVerified ? undefined : 'group'" aria-label="What you are drawing">
      <component
        :is="isVerified ? 'div' : 'button'"
        v-for="type in types"
        :key="type"
        :type="isVerified ? undefined : 'button'"
        :data-testid="`measure-type-${type}`"
        :aria-pressed="isVerified ? undefined : state.type === type"
        class="flex min-h-14 items-center gap-3 rounded-2xl border-2 px-3 text-left transition"
        :class="!isVerified && state.type === type ? 'border-primary bg-primary-soft' : 'border-primary/10 bg-white'"
        @click="isVerified || $emit('type', type)"
      >
        <span class="size-5 shrink-0 rounded-md border-2" :style="{ background: MEASURE_PALETTE[type].fill, borderColor: MEASURE_PALETTE[type].stroke }" aria-hidden="true" />
        <span class="min-w-0">
          <span class="block text-xs font-bold text-primary/60">{{ MEASURE_PALETTE[type].label }}</span>
          <span class="block text-base font-black text-primary" :data-testid="`measure-total-${type}`">{{ formatSquareMetres(getTotal(type)) }}</span>
        </span>
      </component>
    </div>

    <div v-if="state.shapes.length" class="mt-2 flex flex-wrap gap-1.5" :role="isVerified ? undefined : 'group'" aria-label="Your shapes" data-testid="measure-shapes">
      <component
        :is="isVerified ? 'span' : 'button'"
        v-for="(shape, index) in state.shapes"
        :key="index"
        :type="isVerified ? undefined : 'button'"
        :aria-pressed="isVerified ? undefined : state.selected === index"
        class="flex min-h-9 items-center gap-1.5 rounded-full border px-3 text-xs font-bold text-primary"
        :class="state.selected === index ? 'border-primary bg-primary-soft ring-2 ring-accent' : 'border-primary/10 bg-white'"
        :data-testid="`measure-shape-${index}`"
        @click="isVerified || $emit('select', state.selected === index ? null : index)"
      >
        <span class="size-3 shrink-0 rounded-sm border" :style="{ background: MEASURE_PALETTE[shape.type].fill, borderColor: MEASURE_PALETTE[shape.type].stroke }" aria-hidden="true" />{{ MEASURE_PALETTE[shape.type].label }} {{ formatSquareMetres(shape.area) }}
      </component>
    </div>

    <p v-if="isVerified" class="mt-3 flex items-start gap-2 rounded-2xl bg-primary-soft p-3 text-sm text-primary" data-testid="measure-verified">
      <AppIcon name="shield" :size="18" class="mt-0.5 shrink-0" />
      <span>Verified by Evergro. <router-link to="/portal/support" class="font-bold underline">Contact us</router-link> to change it.</span>
    </p>

    <template v-else>
      <p class="mt-2.5 min-h-5 text-center text-sm text-primary/70 md:text-left" data-testid="measure-hint" aria-live="polite">{{ hint }}</p>
      <button
        type="button"
        v-if="!isTapToAdd" data-testid="measure-add-point"
        class="mt-2 flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent text-base font-black text-primary shadow-lg shadow-primary/10 active:scale-[0.98] disabled:opacity-45 md:hidden"
        :disabled="state.isPinMovable"
        @click="$emit('add')"
      >
        <AppIcon name="plus" :size="22" />Add point
      </button>
      <div class="mt-2 grid grid-cols-[1fr_1fr_1fr_1.4fr] gap-2 md:flex md:items-center">
        <button type="button" data-testid="measure-undo" class="tool" :disabled="!drawing" @click="$emit('undo')"><AppIcon name="undo" :size="18" />Undo</button>
        <button type="button" data-testid="measure-finish" class="tool" :disabled="!drawing?.isClosable" @click="$emit('finish')"><AppIcon name="check" :size="18" />Finish</button>
        <button type="button" data-testid="measure-delete" class="tool" :disabled="!isSelected" @click="$emit('delete')"><AppIcon name="trash" :size="18" />Delete</button>
        <p class="hidden flex-1 text-center text-xs text-primary/50 lg:block">
          <kbd>Enter</kbd> finishes, <kbd>Backspace</kbd> undoes, <kbd>Esc</kbd> cancels
        </p>
        <button
          type="button"
          v-if="!isTapToAdd" data-testid="measure-add-point-wide"
          class="hidden min-h-12 items-center justify-center gap-2 rounded-2xl bg-accent px-5 text-sm font-black text-primary disabled:opacity-45 md:ml-auto md:flex lg:ml-0"
          :disabled="state.isPinMovable"
          @click="$emit('add')"
        >
          <AppIcon name="plus" :size="18" />Add point
        </button>
        <button type="button" data-testid="measure-save" class="flex min-h-12 items-center justify-center gap-2 rounded-2xl bg-primary px-6 text-sm font-extrabold text-white shadow-lg shadow-primary/15 disabled:opacity-45" :disabled="!canSave" @click="$emit('save')">
          {{ isSaving ? "Saving…" : "Save" }}
        </button>
      </div>
    </template>
  </section>
</template>

<style scoped>
.tool {
  display: flex;
  min-height: 3rem;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.125rem;
  border-radius: 1rem;
  padding: 0 0.75rem;
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--color-primary);
}
.tool:hover:not(:disabled) {
  background: var(--color-primary-soft);
}
.tool:disabled {
  opacity: 0.35;
}
@media (min-width: 48rem) {
  .tool {
    flex-direction: row;
    gap: 0.375rem;
    font-size: 0.875rem;
  }
}
kbd {
  border-radius: 0.375rem;
  background: var(--color-primary-soft);
  padding: 0.0625rem 0.375rem;
  font-family: inherit;
  font-weight: 700;
}
</style>
