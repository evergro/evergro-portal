<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { getParentPath } from "@/config/navigation";
import AppIcon from "./AppIcon.vue";

const route = useRoute();
const router = useRouter();
const deeper = computed(() => Boolean(route.meta.hideTabs));
const isSupport = computed(() => route.path === "/portal/support");
// A split view (Schedule) shows its detail beside the list on a desktop, so there is no Back or title there
const deeperClass = computed(() => (route.meta.splitView ? "lg:hidden" : ""));

// A screen opened directly has no history to go back to, so Back goes up one level instead
function goBack() {
  if (window.history.state?.back) router.back();
  else router.push(getParentPath(route.path));
}
</script>

<template>
  <header
    class="safe-top border-b border-primary/8 bg-white/90 backdrop-blur-xl"
    :class="deeper ? 'block' : 'hidden md:block'"
  >
    <div class="mx-auto flex h-18 max-w-6xl items-center gap-3 px-4 md:h-20 md:px-8">
      <button
        v-if="deeper"
        type="button"
        class="grid size-11 shrink-0 place-items-center rounded-xl text-primary hover:bg-primary-soft md:hidden"
        aria-label="Go back"
        @click="goBack"
      >
        <AppIcon name="back" />
      </button>
      <div class="hidden min-w-56 md:block" />
      <div class="flex flex-1 items-center gap-2 md:justify-center">
        <button
          v-if="deeper"
          type="button"
          class="hidden size-10 place-items-center rounded-xl text-primary hover:bg-primary-soft md:grid"
          :class="deeperClass"
          aria-label="Go back"
          @click="goBack"
        >
          <AppIcon name="back" :size="20" />
        </button>
        <p v-if="deeper" class="text-lg font-extrabold text-primary md:text-xl" :class="deeperClass">{{ route.meta.title }}</p>
      </div>
      <div class="hidden min-w-56 justify-end md:flex">
        <router-link
          v-if="!isSupport"
          to="/portal/support"
          class="flex min-h-11 items-center gap-2 rounded-xl border border-primary/12 px-4 text-sm font-bold text-primary hover:bg-primary-soft"
        >
          <AppIcon name="message" :size="18" />
          Support
        </router-link>
      </div>
    </div>
  </header>
</template>
