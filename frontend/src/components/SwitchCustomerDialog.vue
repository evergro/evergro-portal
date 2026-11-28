<script setup lang="ts">
import AppButton from "./AppButton.vue";
import CustomerRows from "./CustomerRows.vue";

defineProps<{ open: boolean }>();
defineEmits<{ close: [] }>();
</script>

<template>
  <div v-if="open" class="fixed inset-0 z-50 grid place-items-center bg-primary/40 p-5 backdrop-blur-sm" @click.self="$emit('close')">
    <section class="w-full max-w-sm rounded-3xl bg-white p-6 shadow-2xl" role="dialog" aria-modal="true" aria-label="Switch customer">
      <p class="text-xl font-extrabold text-primary">Switch customer</p>
      <p class="mt-2 text-sm leading-6 text-stone-600">Visits, invoices and payments change to the customer you pick.</p>
      <div class="mt-4">
        <CustomerRows />
      </div>
      <div class="mt-6">
        <AppButton variant="secondary" @click="$emit('close')">Cancel</AppButton>
      </div>
    </section>
  </div>
</template>
