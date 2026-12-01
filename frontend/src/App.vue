<script setup lang="ts">
import AppShell from "@/layouts/AppShell.vue";
import { FrappeUIProvider } from "frappe-ui";
import { ConfigProvider } from "reka-ui";
</script>

<template>
  <!-- html keeps its scrollbar gutter (index.css), so menus and dialogs must not add their own body padding as well -->
  <ConfigProvider :scroll-body="false">
    <FrappeUIProvider>
      <AppShell />
    </FrappeUIProvider>
  </ConfigProvider>
</template>
