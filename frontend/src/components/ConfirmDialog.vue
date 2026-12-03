<script setup lang="ts">
import AppButton from "./AppButton.vue";
withDefaults(
  defineProps<{ open: boolean; title?: string; message?: string; confirmLabel?: string; cancelLabel?: string }>(),
  {
    title: "Log out?",
    message: "You’ll need to sign in again to access your account.",
    confirmLabel: "Log out",
    cancelLabel: "Cancel",
  },
);
defineEmits<{ close: []; confirm: [] }>();
</script>

<template>
  <!-- On the body, so a scrolling column around the caller cannot clip or move the overlay -->
  <Teleport to="body">
  <div v-if="open" class="fixed inset-0 z-50 grid place-items-center bg-primary/40 p-5 backdrop-blur-sm" @click.self="$emit('close')">
    <section class="w-full max-w-sm rounded-3xl bg-white p-6 shadow-2xl" role="dialog" aria-modal="true" :aria-label="title">
      <p class="text-xl font-extrabold text-primary">{{ title }}</p>
      <p class="mt-2 text-sm leading-6 text-stone-600">{{ message }}</p>
      <div class="mt-6 flex gap-3">
        <AppButton variant="secondary" @click="$emit('close')">{{ cancelLabel }}</AppButton>
        <AppButton variant="danger" @click="$emit('confirm')">{{ confirmLabel }}</AppButton>
      </div>
    </section>
  </div>
  </Teleport>
</template>
