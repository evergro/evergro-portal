<script setup lang="ts">
import { computed } from "vue";
import { Dropdown } from "frappe-ui";
import { switchCustomer, useCustomers } from "@/data/useCustomers";
import { useProfile } from "@/data/useProfile";
import AppIcon from "./AppIcon.vue";

// Phones only (Account screen): the current customer, and a list to change it when there is more than one.
// On a laptop the side nav menu does this.
const profile = useProfile();
const customers = useCustomers();
const hasSeveral = computed(() => (customers.data?.length ?? 0) > 1);
const options = computed(() =>
  (customers.data ?? []).map((customer) => ({
    label: customer.name,
    description: customer.isActive ? "Current" : undefined,
    selected: customer.isActive,
    onClick: () => {
      if (!customer.isActive) switchCustomer(customer.id, customer.name);
    },
  })),
);
</script>

<template>
  <div v-if="profile.data" class="rounded-3xl border border-primary/7 bg-white p-4 card-shadow" data-testid="customer-select">
    <Dropdown v-if="hasSeveral" :options="options" align="start" :match-trigger-width="true">
      <template #trigger="{ open }">
        <button type="button" class="flex w-full items-center gap-3 text-left" aria-label="Change customer">
          <span class="min-w-0 flex-1">
            <span class="block text-xs font-extrabold tracking-[0.16em] text-primary/50 uppercase">Current customer</span>
            <span class="mt-1 block truncate font-semibold text-primary" data-testid="customer-name">{{ profile.data.customerName }}</span>
          </span>
          <AppIcon name="chevron" :size="18" class="shrink-0 text-stone-400 transition" :class="open ? '-rotate-90' : 'rotate-90'" />
        </button>
      </template>
    </Dropdown>
    <div v-else>
      <p class="text-xs font-extrabold tracking-[0.16em] text-primary/50 uppercase">Current customer</p>
      <p class="mt-1 truncate font-semibold text-primary" data-testid="customer-name">{{ profile.data.customerName }}</p>
    </div>
  </div>
</template>
