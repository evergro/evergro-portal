<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { useNotifications } from "@/data/useNotifications";
import NotificationList from "./NotificationList.vue";

// The desktop panel that slides out beside the side menu (spec 044 Decision 12). Escape or a click outside closes it.
const props = defineProps<{ isOpen: boolean }>();
const emit = defineEmits<{ close: [] }>();
const notifications = useNotifications();

watch(
  () => props.isOpen,
  (isOpen) => isOpen && notifications.reload(),
);

function closeOnEscape(event: KeyboardEvent) {
  if (props.isOpen && event.key === "Escape") emit("close");
}
onMounted(() => document.addEventListener("keydown", closeOnEscape));
onBeforeUnmount(() => document.removeEventListener("keydown", closeOnEscape));
</script>

<template>
  <Transition enter-from-class="opacity-0" leave-to-class="opacity-0" enter-active-class="transition duration-200" leave-active-class="transition duration-150">
    <div v-if="isOpen" class="fixed inset-y-0 right-0 left-64 z-20 hidden bg-primary/20 md:block" data-testid="notification-panel-backdrop" @click="emit('close')" />
  </Transition>
  <Transition enter-from-class="-translate-x-full" leave-to-class="-translate-x-full" enter-active-class="transition duration-300 ease-out" leave-active-class="transition duration-200 ease-in">
    <aside
      v-if="isOpen"
      id="notification-panel"
      class="fixed inset-y-0 left-64 z-30 hidden w-96 flex-col border-r border-primary/8 bg-page shadow-2xl md:flex"
      role="dialog"
      aria-label="Notifications"
      data-testid="notification-panel"
    >
      <div class="flex items-center justify-between px-6 pt-7 pb-2">
        <h2 class="text-xl font-black text-primary">Notifications</h2>
        <button type="button" class="grid size-10 place-items-center rounded-xl text-primary hover:bg-primary-soft" aria-label="Close notifications" @click="emit('close')">
          <AppIcon name="close" :size="18" />
        </button>
      </div>
      <div class="flex-1 overflow-y-auto px-5 pb-8">
        <NotificationList @open="emit('close')" />
      </div>
    </aside>
  </Transition>
</template>
