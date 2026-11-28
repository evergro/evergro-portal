<script setup lang="ts">
import { computed, ref } from "vue";
import { Dropdown } from "frappe-ui";
import { useCustomers } from "@/data/useCustomers";
import { useProfile } from "@/data/useProfile";
import { logout } from "@/config/session";
import AppIcon from "./AppIcon.vue";
import ConfirmDialog from "./ConfirmDialog.vue";
import SwitchCustomerDialog from "./SwitchCustomerDialog.vue";
import UserAvatar from "./UserAvatar.vue";

// The one place the person and the customer they act for are shown, and where they switch customer or log out.
// `sidebar` is the bottom of the side nav on desktop. `avatar` is the round button on phones.
defineProps<{ variant: "sidebar" | "avatar" }>();

const profile = useProfile();
const customers = useCustomers();
const confirmOpen = ref(false);
const switchOpen = ref(false);

const hasSeveralCustomers = computed(() => (customers.data?.length ?? 0) > 1);

// The first row says which customer is current. A second popup does the switching.
const options = computed(() => [
  { label: profile.data?.customerName ?? "", description: "Current customer", selected: true },
  ...(hasSeveralCustomers.value ? [{ label: "Switch customer", onClick: () => (switchOpen.value = true) }] : []),
  { group: "", hideLabel: true, options: [
    { label: "Account", route: "/portal/account" },
    { label: "Log out", theme: "red" as const, onClick: () => (confirmOpen.value = true) },
  ] },
]);
</script>

<template>
  <div v-if="profile.data">
    <Dropdown
      :options="options"
      :side="variant === 'sidebar' ? 'top' : 'bottom'"
      :align="variant === 'sidebar' ? 'start' : 'end'"
      :match-trigger-width="variant === 'sidebar'"
    >
      <template #trigger>
        <button
          v-if="variant === 'sidebar'"
          type="button"
          aria-label="Account menu"
          class="flex w-full items-center gap-3 rounded-2xl p-2 text-left text-white hover:bg-white/8"
        >
          <UserAvatar :avatar="profile.data.avatar" :image="profile.data.image" class="size-10 shrink-0" />
          <span class="min-w-0 flex-1">
            <span class="block truncate text-sm font-bold">{{ profile.data.name }}</span>
            <span class="block truncate text-xs text-white/60">{{ profile.data.customerName }}</span>
          </span>
          <AppIcon name="chevron" :size="16" class="-rotate-90 text-white/60" />
        </button>
        <button v-else type="button" aria-label="Account menu" class="rounded-full">
          <UserAvatar :avatar="profile.data.avatar" :image="profile.data.image" class="size-12" />
        </button>
      </template>
    </Dropdown>
    <SwitchCustomerDialog :open="switchOpen" @close="switchOpen = false" />
    <ConfirmDialog :open="confirmOpen" @close="confirmOpen = false" @confirm="logout" />
  </div>
</template>
