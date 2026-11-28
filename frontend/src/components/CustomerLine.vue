<script setup lang="ts">
import { useProfile } from "@/data/useProfile";

// Which customer the person is acting for, as plain text. The menu in AccountMenu is where they change it.
const profile = useProfile();
</script>

<template>
  <p v-if="profile.data" class="text-xs font-bold text-primary/55">
    Customer: <span class="text-primary" data-testid="customer-name">{{ profile.data.customerName }}</span>
  </p>
</template>
