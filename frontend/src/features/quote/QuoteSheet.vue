<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";

// A bottom sheet on a phone, a centred panel on a desktop (the owner's mockup)
defineProps<{ title: string; subtitle?: string }>();
const emit = defineEmits<{ close: [] }>();

const panel = ref<HTMLElement>();
const onKey = (event: KeyboardEvent) => event.key === "Escape" && emit("close");
onMounted(() => {
  window.addEventListener("keydown", onKey);
  document.body.style.overflow = "hidden";
  panel.value?.focus();
});
onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKey);
  document.body.style.overflow = "";
});
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-end justify-center bg-primary/50 backdrop-blur-sm md:items-center md:p-6" @click.self="emit('close')">
    <section ref="panel" tabindex="-1" class="sheet flex max-h-[92dvh] w-full max-w-lg flex-col overflow-hidden rounded-t-[2rem] bg-white shadow-2xl outline-none md:rounded-[2rem]" role="dialog" aria-modal="true" :aria-label="title">
      <header class="flex items-start justify-between gap-4 px-6 pt-6">
        <div>
          <h2 class="text-2xl font-black tracking-tight text-primary">{{ title }}</h2>
          <p v-if="subtitle" class="mt-1 text-sm leading-6 text-stone-500">{{ subtitle }}</p>
        </div>
        <button type="button" class="-mr-2 -mt-1 grid size-11 shrink-0 place-items-center rounded-full text-primary hover:bg-primary-soft" aria-label="Close" @click="emit('close')"><AppIcon name="close" :size="20" /></button>
      </header>
      <div class="flex-1 overflow-y-auto px-6 py-5"><slot /></div>
      <footer class="safe-bottom border-t border-primary/8 px-6 pt-4"><slot name="footer" /></footer>
    </section>
  </div>
</template>

<style scoped>
.sheet { animation: sheet-in 0.3s cubic-bezier(0.2, 0.8, 0.2, 1); }
@keyframes sheet-in { from { transform: translateY(40px); opacity: 0; } to { transform: none; opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .sheet { animation: none; } }
</style>
