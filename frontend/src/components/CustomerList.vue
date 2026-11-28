<script setup lang="ts">
import { useCustomers } from "@/data/useCustomers";
import AppCard from "./AppCard.vue";
import CustomerRows from "./CustomerRows.vue";

// Shown on the Account screen only when the person has more than one customer
const customers = useCustomers();
</script>

<template>
  <AppCard v-if="customers.data && customers.data.length > 1" class="!py-1">
    <p class="px-1 pt-3 text-xs font-extrabold tracking-[0.16em] text-primary/50 uppercase">Your customers</p>
    <CustomerRows />
  </AppCard>
</template>
