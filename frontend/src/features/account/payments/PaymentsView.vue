<script setup lang="ts">
import { useBillingDay, describePaymentDate } from "@/data/useBillingDay";
import ThumbPage from "@/components/ThumbPage.vue";
import AppCard from "@/components/AppCard.vue";
import ListRow from "@/components/ListRow.vue";

const billingDay = useBillingDay();
</script>

<template>
  <ThumbPage>
    <AppCard class="!py-1">
      <ListRow label="Pay Current Invoice" icon="card" to="/portal/account/payments/checkout" />
      <ListRow label="Transactions" icon="calendar" to="/portal/account/payments/transactions" />
      <ListRow
        label="Payment date"
        icon="calendar"
        to="/portal/account/payments/payment-date"
        :description="billingDay.data ? describePaymentDate(billingDay.data.day) : ''"
        data-testid="payment-date-row"
      />
      <ListRow label="Active Card" icon="card" to="/portal/account/payments/card" />
    </AppCard>
  </ThumbPage>
</template>
