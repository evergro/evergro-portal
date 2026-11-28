<script setup lang="ts">
import { computed } from "vue";
import { Dropdown } from "frappe-ui";
import { switchCustomer, useCustomers } from "@/data/useCustomers";
import { useProfile } from "@/data/useProfile";
import AppIcon from "./AppIcon.vue";

// The line under the person's name: which customer they are acting for. It is a menu when they have more than one.
const profile = useProfile();
const customers = useCustomers();
const hasSeveral = computed(() => (customers.data?.length ?? 0) > 1);
const options = computed(() =>
  (customers.data ?? []).map((customer) => ({
    label: customer.name,
    selected: customer.isActive,
    onClick: () => {
      if (!customer.isActive) switchCustomer(customer.id, customer.name);
    },
  })),
);
</script>

<template>
  <div v-if="profile.data" class="text-xs font-bold text-primary/55" data-testid="customer-line">
    <Dropdown v-if="hasSeveral" :options="options" align="start">
      <template #trigger="{ open }">
        <button
          type="button"
          class="-ml-2 flex min-h-8 items-center gap-1.5 rounded-lg px-2 hover:bg-primary-soft"
          aria-label="Switch customer"
        >
          <span>Customer: <span class="text-primary" data-testid="customer-name">{{ profile.data.customerName }}</span></span>
          <AppIcon name="chevron" :size="14" :class="open ? '-rotate-90' : 'rotate-90'" />
        </button>
      </template>
    </Dropdown>
    <p v-else>Customer: <span class="text-primary" data-testid="customer-name">{{ profile.data.customerName }}</span></p>
  </div>
</template>
