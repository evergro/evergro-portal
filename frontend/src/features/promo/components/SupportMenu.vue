<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { getPhoneLink, getWhatsappLink, usePublicSupport } from "@/data/useSupport";

// The same support options as the portal's Support tab, for guests: Call us and WhatsApp us, from the same numbers
defineProps<{ dark?: boolean }>();
const support = usePublicSupport();
const isOpen = ref(false);
const onKey = (event: KeyboardEvent) => event.key === "Escape" && (isOpen.value = false);
onMounted(() => document.addEventListener("keydown", onKey));
onBeforeUnmount(() => document.removeEventListener("keydown", onKey));
</script>

<template>
  <div v-if="support.phone || support.whatsapp" class="relative z-50">
    <button
      type="button"
      data-testid="promo-support"
      aria-haspopup="menu"
      :aria-expanded="isOpen"
      class="flex min-h-11 items-center gap-2 rounded-xl px-3 text-sm font-bold"
      :class="dark ? 'text-white hover:bg-white/10' : 'text-primary hover:bg-primary-soft'"
      @click="isOpen = !isOpen"
    >
      <AppIcon name="message" :size="18" />Support
    </button>
    <template v-if="isOpen">
      <button type="button" class="fixed inset-0 z-40 cursor-default" aria-label="Close support options" tabindex="-1" @click="isOpen = false" />
      <div role="menu" class="absolute right-0 z-50 mt-2 w-56 space-y-1 rounded-2xl bg-white p-2 text-primary shadow-xl shadow-black/25">
        <a v-if="support.phone" role="menuitem" data-testid="support-call" :href="getPhoneLink(support.phone)" class="flex min-h-12 items-center gap-3 rounded-xl px-3 font-bold hover:bg-primary-soft"><AppIcon name="phone" :size="18" />Call us</a>
        <a v-if="support.whatsapp" role="menuitem" data-testid="support-whatsapp" :href="getWhatsappLink(support.whatsapp)" target="_blank" rel="noopener" class="flex min-h-12 items-center gap-3 rounded-xl px-3 font-bold hover:bg-primary-soft"><AppIcon name="message" :size="18" />WhatsApp us</a>
      </div>
    </template>
  </div>
</template>
