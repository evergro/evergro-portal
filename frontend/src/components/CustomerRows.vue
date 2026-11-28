<script setup lang="ts">
import { switchCustomer, useCustomers } from "@/data/useCustomers";
import AppIcon from "./AppIcon.vue";

// The person's customers as one-tap rows, with a tick on the active one. Used by the Account card and the switch popup.
const customers = useCustomers();
</script>

<template>
  <button
    v-for="customer in customers.data"
    :key="customer.id"
    type="button"
    :aria-pressed="customer.isActive"
    class="flex min-h-14 w-full items-center gap-4 border-b border-stone-100 px-1 text-left text-primary last:border-0"
    @click="!customer.isActive && switchCustomer(customer.id, customer.name)"
  >
    <span
      class="grid size-6 shrink-0 place-items-center rounded-full border-2"
      :class="customer.isActive ? 'border-primary bg-primary text-white' : 'border-stone-300'"
    >
      <AppIcon v-if="customer.isActive" name="check" :size="14" />
    </span>
    <span class="flex-1 font-semibold">{{ customer.name }}</span>
  </button>
</template>
