<script setup lang="ts">
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import QuoteBeforeAfter from "./QuoteBeforeAfter.vue";
import { formatLineAmount } from "@/data/useQuote";
import type { SharedQuote, SharedQuoteLine } from "@/types";

const props = defineProps<{ quote: SharedQuote }>();
const added = defineModel<string[]>({ required: true });

const included = computed(() => props.quote.lines.filter((line) => !line.isOptional));
const extras = computed(() => props.quote.lines.filter((line) => line.isOptional));
const isOpen = computed(() => props.quote.status === "open");
const suffix = (line: SharedQuoteLine) => (line.amount === 0 ? "" : line.frequency === "monthly" ? "a month" : "once off");
const toggle = (id: string) => (added.value = added.value.includes(id) ? added.value.filter((other) => other !== id) : [...added.value, id]);
const heading = "text-xs font-extrabold uppercase tracking-[0.14em] text-primary/55";
// Only a monthly plan has a notice period; a once-off job has nothing to cancel (spec 052)
const trust = computed(() => [
  { icon: "shield", text: "Fully insured" },
  { icon: "eye", text: "Photos after every visit" },
  ...(props.quote.kind === "plan" ? [{ icon: "clock", text: "To stop your plan, contact us" }] : []),
]);
</script>

<template>
  <div class="min-w-0 space-y-8" data-testid="quote-lines">
    <section>
      <h2 :class="heading">What is included</h2>
      <ul class="mt-3 space-y-3">
        <li v-for="line in included" :key="line.id" class="card-shadow rounded-3xl border border-primary/10 bg-white p-4 md:p-5">
          <div class="flex items-start gap-4">
          <span class="mt-0.5 grid size-7 shrink-0 place-items-center rounded-full bg-primary text-white"><AppIcon name="check" :size="15" /></span>
          <span class="min-w-0 flex-1">
            <span class="block font-extrabold text-primary">{{ line.name }}</span>
            <span v-if="line.description" class="mt-0.5 block text-sm leading-5 text-stone-500">{{ line.description }}</span>
          </span>
          <span class="shrink-0 text-right"><span class="block text-lg font-black tabular-nums text-primary">{{ formatLineAmount(line.amount) }}</span><span class="block text-xs font-semibold text-primary/55">{{ suffix(line) }}</span></span>
          </div>
          <QuoteBeforeAfter :line="line" />
        </li>
      </ul>
    </section>

    <section v-if="extras.length">
      <h2 :class="heading">Often bought together</h2>
      <p class="mt-1 text-sm text-stone-500">Optional. Add them now and we plan them with the rest of the work.</p>
      <ul class="mt-3 grid gap-3 md:grid-cols-2">
        <li v-for="line in extras" :key="line.id" class="card-shadow flex flex-col rounded-3xl border bg-white p-4 transition" :class="added.includes(line.id) ? 'border-primary ring-1 ring-primary' : 'border-primary/10'">
          <span class="block font-extrabold text-primary">{{ line.name }}</span>
          <span v-if="line.description" class="mt-1 block text-sm leading-5 text-stone-500">{{ line.description }}</span>
          <QuoteBeforeAfter :line="line" />
          <span class="mt-auto flex items-end justify-between gap-3 pt-3">
            <span><span class="block font-black tabular-nums text-primary">{{ formatLineAmount(line.amount) }}</span><span class="block text-xs font-semibold text-primary/55">{{ suffix(line) }}</span></span>
            <button v-if="isOpen" type="button" class="flex min-h-11 shrink-0 items-center gap-1.5 rounded-xl px-4 text-sm font-extrabold transition active:scale-[0.97]" :class="added.includes(line.id) ? 'bg-primary text-white' : 'border border-primary/20 text-primary hover:bg-primary-soft'" :aria-pressed="added.includes(line.id)" :data-testid="`quote-optional-${line.id}`" @click="toggle(line.id)"><AppIcon :name="added.includes(line.id) ? 'check' : 'plus'" :size="15" />{{ added.includes(line.id) ? "Added" : "Add" }}</button>
          </span>
        </li>
      </ul>
    </section>

    <ul class="grid gap-3" :class="trust.length === 3 ? 'md:grid-cols-3' : 'md:grid-cols-2'" data-testid="quote-trust">
      <li v-for="item in trust" :key="item.text" class="flex items-center gap-3 rounded-2xl bg-primary-soft p-3">
        <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-white text-primary"><AppIcon :name="item.icon" :size="19" /></span>
        <span class="text-sm font-extrabold text-primary">{{ item.text }}</span>
      </li>
    </ul>
  </div>
</template>
