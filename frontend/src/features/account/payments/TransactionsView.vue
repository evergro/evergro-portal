<script setup lang="ts">
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import AsyncState from "@/components/AsyncState.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { getInvoiceDownloadUrl, useTransactions } from "@/data/usePayments";
import { useIsByTransfer } from "@/data/useCustomers";
import type { Transaction } from "@/types";

const transactions = useTransactions();
const isByTransfer = useIsByTransfer();

const canPay = (transaction: Transaction) =>
  !isByTransfer.value && transaction.type === "Invoice" && transaction.status !== "Paid";
</script>

<template>
  <div class="mx-auto max-w-2xl px-4 pt-6 md:px-8 md:pt-10">
    <AsyncState :resource="transactions" empty-text="No invoices or payments yet.">
      <AppCard class="!py-1">
        <div
          v-for="transaction in transactions.data"
          :key="transaction.id"
          data-testid="transaction"
          class="flex items-center gap-2 border-b border-stone-100 last:border-0"
        >
          <component
            :is="canPay(transaction) ? 'router-link' : 'div'"
            :to="canPay(transaction) ? { path: '/portal/account/payments/checkout', query: { invoice: transaction.id } } : undefined"
            class="flex min-h-20 min-w-0 flex-1 items-center gap-4 py-4"
            :class="
              canPay(transaction)
                ? 'group -mx-2 rounded-2xl px-2 transition hover:bg-primary-soft'
                : ''
            "
          >
            <span class="hidden size-11 shrink-0 place-items-center rounded-2xl bg-primary-soft text-xs font-black text-primary sm:grid">{{ transaction.type === "Invoice" ? "INV" : "PAY" }}</span>
            <!-- On a phone the amount goes under the number, so the number keeps one line -->
            <div class="flex min-w-0 flex-1 flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
              <div class="min-w-0 flex-1"><p class="whitespace-nowrap text-sm font-bold text-primary sm:text-base">{{ transaction.id }}</p><p class="mt-1 text-xs text-stone-500">{{ transaction.type }} · {{ transaction.date }}</p></div>
              <div class="flex items-center gap-3 sm:block sm:text-right"><p class="font-extrabold text-primary">R {{ transaction.amount.toFixed(2) }}</p><StatusBadge class="sm:mt-1" :status="transaction.status" /></div>
            </div>
            <AppIcon
              v-if="canPay(transaction)"
              name="chevron"
              :size="18"
              class="shrink-0 text-primary/35 transition group-hover:translate-x-0.5 group-hover:text-primary"
            />
          </component>
          <a
            v-if="transaction.type === 'Invoice'"
            :href="getInvoiceDownloadUrl(transaction.id)"
            :download="`${transaction.id}.pdf`"
            :aria-label="`Download ${transaction.id}`"
            :title="`Download ${transaction.id}`"
            class="grid size-11 shrink-0 place-items-center rounded-xl text-primary/60 transition hover:bg-primary-soft hover:text-primary"
          >
            <AppIcon name="download" :size="19" />
          </a>
          <span v-else class="size-11 shrink-0" aria-hidden="true" />
        </div>
      </AppCard>
    </AsyncState>
  </div>
</template>
