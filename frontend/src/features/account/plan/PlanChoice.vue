<script setup lang="ts">
// One option on the pause and change screens: a big tappable card, never colour alone (the current plan also says so)
defineProps<{ title: string; detail?: string; price?: string; priceNote?: string; badge?: string; problem?: string; isCurrent?: boolean; disabled?: boolean }>();
</script>

<template>
  <button
    type="button"
    :disabled="disabled"
    class="card-shadow flex w-full flex-col gap-1 rounded-3xl border p-5 text-left transition active:scale-[0.99] disabled:cursor-not-allowed"
    :class="isCurrent ? 'border-primary bg-primary-soft' : ['border-primary/6 bg-white hover:border-primary/30', disabled ? 'opacity-60' : '']"
  >
    <span v-if="badge" class="mb-1 inline-flex w-fit rounded-full bg-primary px-2.5 py-1 text-xs font-bold text-white">{{ badge }}</span>
    <span class="font-extrabold text-primary">{{ title }}</span>
    <span v-if="price" class="text-2xl font-extrabold text-primary">{{ price }}<span v-if="priceNote" class="ml-1 text-sm font-semibold text-stone-600">{{ priceNote }}</span></span>
    <span v-if="detail" class="text-sm text-stone-600">{{ detail }}</span>
    <span v-if="problem" class="mt-1 text-sm font-semibold text-amber-800">{{ problem }}</span>
  </button>
</template>
