<script setup lang="ts">
import { computed } from "vue";
import { Dropdown } from "frappe-ui";
import { switchCustomer, useCustomers } from "@/data/useCustomers";
import AppIcon from "./AppIcon.vue";

const customers = useCustomers();
const active = computed(() => customers.data?.find((customer) => customer.isActive));
const options = computed(() =>
  (customers.data ?? []).map((customer) => ({
    label: customer.name,
    selected: customer.isActive,
    onClick: () => {
      if (!customer.isActive) switchCustomer(customer.id);
    },
  })),
);
</script>

<template>
  <Dropdown v-if="customers.data && customers.data.length > 1" :options="options" align="start">
    <template #trigger="{ open }">
      <button
        type="button"
        class="flex min-h-10 items-center gap-2 rounded-xl px-2 text-sm font-bold text-primary hover:bg-primary-soft"
        aria-label="Switch account"
      >
        <span>{{ active?.name }}</span>
        <AppIcon name="chevron" :size="16" :class="open ? '-rotate-90' : 'rotate-90'" />
      </button>
    </template>
  </Dropdown>
</template>
