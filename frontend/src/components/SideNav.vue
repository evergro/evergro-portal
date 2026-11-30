<script setup lang="ts">
import { useRoute } from "vue-router";
import { getActiveTab, tabs } from "@/config/navigation";
import AccountMenu from "./AccountMenu.vue";
import AppIcon from "./AppIcon.vue";
import logoIcon from "@/assets/logo-icon.svg";
import logoWordmark from "@/assets/logo-wordmark-white.png";

const route = useRoute();
</script>

<template>
  <aside class="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col bg-primary p-5 text-white md:flex">
    <div class="flex items-center gap-3 px-2 py-5">
      <img :src="logoIcon" alt="" class="size-10 shrink-0 rounded-2xl ring-1 ring-white/15" />
      <div class="min-w-0">
        <img :src="logoWordmark" alt="Evergro Landscapers" class="h-5 w-auto" />
        <p class="mt-1 text-xs leading-none text-white/55">Customer portal</p>
      </div>
    </div>
    <nav class="mt-8 space-y-2">
      <router-link
        v-for="tab in tabs"
        :key="tab.to"
        :to="tab.to"
        class="flex min-h-12 items-center gap-3 rounded-2xl px-4 text-sm font-bold transition hover:bg-white/8 hover:text-white"
        :class="getActiveTab(route.path) === tab.to ? 'bg-white/12 text-white' : 'text-white/60'"
        :aria-current="getActiveTab(route.path) === tab.to ? 'page' : undefined"
      >
        <AppIcon :name="tab.icon" :size="20" />
        {{ tab.label }}
        <span class="ml-auto size-2 rounded-full bg-accent" :class="getActiveTab(route.path) === tab.to ? 'opacity-100' : 'opacity-0'" />
      </router-link>
    </nav>
    <div class="mt-auto">
      <AccountMenu variant="sidebar" />
    </div>
  </aside>
</template>
