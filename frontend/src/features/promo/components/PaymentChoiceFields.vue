<script setup lang="ts">
import { computed } from "vue";
import { formatRand } from "@/data/useOfferFlow";
import type { PaymentChoiceId, PaymentChoices } from "@/types";
import { getChoiceText } from "../paymentChoice";

// How the new customer pays (spec 043): three big cards, each with what it charges now, worked out on the server
const props = defineProps<{ choices: PaymentChoices | null; isLoading: boolean }>();
const payment = defineModel<PaymentChoiceId>({ required: true });
const rows = computed(() => (props.choices ? props.choices.choices.map((choice) => ({ id: choice.id, ...getChoiceText(choice, props.choices!) })) : []));
</script>

<template>
  <fieldset class="mt-5" data-testid="offer-payment">
    <legend class="text-sm font-bold">How do you want to pay?</legend>
    <p v-if="isLoading && !choices" class="mt-2 text-sm text-white/60" role="status">Working out your amounts…</p>
    <div v-else class="mt-2 grid gap-2" role="radiogroup" aria-label="How do you want to pay?">
      <button
        v-for="row in rows"
        :key="row.id"
        type="button"
        role="radio"
        :aria-checked="payment === row.id"
        :data-testid="`offer-payment-${row.id}`"
        class="flex w-full items-start gap-3 rounded-2xl border p-4 text-left"
        :class="payment === row.id ? 'border-accent bg-white/12' : 'border-white/15 bg-white/7 hover:bg-white/10'"
        @click="payment = row.id"
      >
        <span class="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full border-2" :class="payment === row.id ? 'border-accent' : 'border-white/40'" aria-hidden="true">
          <span v-if="payment === row.id" class="size-2.5 rounded-full bg-accent" />
        </span>
        <span class="min-w-0 flex-1">
          <span class="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
            <span class="font-bold">{{ row.title }}<span v-if="row.badge" class="ml-2 rounded-full bg-accent px-2 py-0.5 text-xs font-extrabold text-primary">{{ row.badge }}</span></span>
            <span class="text-lg font-black text-accent" :data-testid="`offer-payment-${row.id}-amount`">{{ row.amount }}</span>
          </span>
          <span class="mt-1 block text-sm leading-5 text-white/70">{{ row.detail }}</span>
          <!-- The year's working with the invoice's own numbers (spec 048) -->
          <span v-if="row.working.length" class="mt-3 block border-t border-white/12 pt-2 text-sm" :data-testid="`offer-payment-${row.id}-working`">
            <span v-for="line in row.working" :key="line.label" class="flex justify-between gap-3 py-0.5" :class="line.isTotal ? 'mt-1 border-t border-white/12 pt-1.5 font-black text-white' : 'text-white/75'">
              <span>{{ line.label }}</span><span class="tabular-nums" :class="line.isTotal ? '' : 'font-bold'">{{ line.amount }}</span>
            </span>
          </span>
        </span>
      </button>
    </div>
    <p v-if="choices?.onceOffTotal" class="mt-1.5 text-xs text-white/60">Your once-off clean-up ({{ formatRand(choices.onceOffTotal) }}) is charged to your card on your first visit day.</p>
  </fieldset>
</template>
