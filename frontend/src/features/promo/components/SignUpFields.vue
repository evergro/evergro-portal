<script setup lang="ts">
import { ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import type { OpenDay } from "@/types";
import { formatVisitDay, MINIMUM_PASSWORD_LENGTH } from "../signUp";

// What only a sign-up asks (spec 029): the password, typed once and never kept in the browser, and the first visit day
// from the zone's open days. The first day is chosen for the visitor; a later one is one tap.
defineProps<{ openDays: OpenDay[]; isLoadingDays: boolean; inputClass: string }>();
const password = defineModel<string>("password", { required: true });
const startDate = defineModel<string>("startDate", { required: true });
const isShown = ref(false);
</script>

<template>
  <label class="mt-4 block text-sm font-bold">Choose a password
    <span class="relative mt-1.5 block">
      <input v-model="password" :type="isShown ? 'text' : 'password'" autocomplete="new-password" data-testid="offer-password" :class="[inputClass, '!mt-0 pr-14']" />
      <button type="button" class="absolute inset-y-0 right-1 grid w-12 place-items-center text-white/70 hover:text-white" :aria-label="isShown ? 'Hide password' : 'Show password'" :aria-pressed="isShown" @click="isShown = !isShown"><AppIcon :name="isShown ? 'eye-off' : 'eye'" :size="18" /></button>
    </span>
    <span class="mt-1 block text-xs font-normal text-white/60">At least {{ MINIMUM_PASSWORD_LENGTH }} characters. You log in to the portal with your email and this password.</span>
  </label>
  <fieldset class="mt-5" data-testid="offer-first-visit">
    <legend class="text-sm font-bold">Your first visit</legend>
    <p v-if="isLoadingDays" class="mt-2 text-sm text-white/60" role="status">Finding your crew's next days…</p>
    <div v-else class="mt-2 grid grid-cols-2 gap-2" role="radiogroup" aria-label="First visit day">
      <button
        v-for="day in openDays"
        :key="day.date"
        type="button"
        role="radio"
        :aria-checked="startDate === day.date"
        :data-testid="`offer-day-${day.date}`"
        class="min-h-11 rounded-xl border px-3 py-2 text-left text-sm leading-5 font-bold"
        :class="startDate === day.date ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7 hover:bg-white/12'"
        @click="startDate = day.date"
      >{{ formatVisitDay(day.date) }}</button>
    </div>
    <p class="mt-1.5 text-xs text-white/60">Your first invoice comes on this day, and its day of the month becomes your billing day.</p>
  </fieldset>
</template>
