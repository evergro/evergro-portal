<script setup lang="ts">
import { nextTick } from "vue";
import { DatePicker } from "frappe-ui";
import AppIcon from "@/components/AppIcon.vue";

// frappe-ui's calendar in our field's look. index.css themes its popup
const props = defineProps<{
  id: string;
  label: string;
  placeholder: string;
  min?: string;
  max?: string;
  error?: string;
  disabled?: boolean;
  hideLabel?: boolean;
  // Words shown in place of the picked date (the billing day, for example)
  displayText?: string;
  // On the dark offer pages: the field in their look (spec 040)
  dark?: boolean;
}>();
const model = defineModel<string>({ default: "" });

// The calendar opens on today's month. When the first pickable date is in a later month (tomorrow on the last day of a month),
// every day shown would be greyed out, so step to that month. frappe-ui has no prop for the starting month.
async function showFirstPickableMonth(isOpen: boolean) {
  const today = new Date();
  const thisMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;
  if (!isOpen || model.value || !props.min || props.min.slice(0, 7) <= thisMonth) return;
  await nextTick();
  document.querySelector<HTMLButtonElement>("[data-slot='content']:has([aria-label='Calendar dates']) button[aria-label='next']")?.click();
}

const inputClass = props.dark
  ? "min-h-12 w-full rounded-2xl border bg-white/10 px-4 text-base text-white outline-none focus:border-accent"
  : "min-h-12 w-full rounded-2xl border bg-stone-50 px-4 text-sm outline-none focus:border-primary focus:ring-3 focus:ring-primary/8";
const borderClass = props.dark ? "border-white/15" : "border-primary/12";
</script>

<template>
  <div>
    <span :id="`${props.id}-label`" class="mb-2 block text-sm font-bold" :class="[props.dark ? 'text-white' : 'text-primary', { 'sr-only': props.hideLabel }]">{{ props.label }}</span>
    <DatePicker v-model="model" format="D MMMM YYYY" :min="props.min" :max="props.max" :disabled="props.disabled" @update:open="showFirstPickableMonth">
      <template #trigger="{ open, setOpen, displayLabel }">
        <button
          :id="props.id"
          type="button"
          :aria-labelledby="`${props.id}-label`"
          aria-haspopup="dialog"
          :aria-expanded="open"
          :aria-invalid="!!props.error"
          :aria-describedby="`${props.id}-error`"
          :disabled="props.disabled"
          :class="[inputClass, props.error ? 'border-red-400' : borderClass, props.disabled ? 'opacity-60' : '']"
          class="flex items-center justify-between text-left"
          @click="setOpen(!open)"
        >
          <span :class="displayLabel ? (props.dark ? 'text-white' : 'text-stone-900') : props.dark ? 'text-white/50' : 'text-stone-400'">{{ (displayLabel && props.displayText) || displayLabel || props.placeholder }}</span>
          <AppIcon name="calendar" :size="18" class="shrink-0" :class="props.dark ? 'text-accent' : 'text-primary'" />
        </button>
      </template>
    </DatePicker>
    <span :id="`${props.id}-error`" class="mt-1.5 block text-xs font-semibold text-red-700" role="alert">{{ props.error }}</span>
    <slot name="note" />
  </div>
</template>
