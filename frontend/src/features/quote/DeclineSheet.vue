<script setup lang="ts">
import { ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppIcon from "@/components/AppIcon.vue";
import QuoteSheet from "./QuoteSheet.vue";

defineProps<{ busy: boolean; error: string }>();
const emit = defineEmits<{ close: []; decline: [values: { reason: string; note: string }] }>();

// The value is the Quotation Lost Reason on the server (spec 050 Decision 5)
const reasons = [
  { value: "Too expensive", label: "It costs too much" },
  { value: "Found someone else", label: "I found someone else" },
  { value: "Not needed now", label: "I do not need it right now" },
  { value: "Wrong scope", label: "The work listed is not right" },
  { value: "Something else", label: "Something else" },
];
const reason = ref("");
const note = ref("");
</script>

<template>
  <QuoteSheet title="Decline this quote?" subtitle="Tell us why, so we can do better. You can reopen it while it is still valid." @close="emit('close')">
    <div class="space-y-2" role="radiogroup" aria-label="Reason">
      <button v-for="option in reasons" :key="option.value" type="button" role="radio" :aria-checked="reason === option.value" class="flex min-h-12 w-full items-center gap-3 rounded-2xl border px-4 text-left text-sm font-bold text-primary transition" :class="reason === option.value ? 'border-primary bg-primary-soft ring-2 ring-primary' : 'border-primary/12'" @click="reason = option.value">
        <span class="grid size-5 shrink-0 place-items-center rounded-full border-2" :class="reason === option.value ? 'border-primary bg-primary text-white' : 'border-primary/25'"><AppIcon v-if="reason === option.value" name="check" :size="11" /></span>{{ option.label }}
      </button>
      <textarea v-model="note" rows="2" maxlength="500" aria-label="Anything else" placeholder="Anything else? (optional)" class="mt-2 w-full resize-none rounded-2xl border border-primary/12 bg-stone-50 px-4 py-3 text-base text-primary outline-none focus:border-primary" />
    </div>
    <p v-if="error" role="alert" class="mt-3 text-sm font-semibold text-red-700">{{ error }}</p>
    <template #footer>
      <AppButton :disabled="!reason || busy" data-testid="quote-decline-confirm" @click="emit('decline', { reason, note })">Confirm decline</AppButton>
      <button type="button" class="min-h-12 w-full text-sm font-bold text-primary/70" @click="emit('close')">Keep my quote</button>
    </template>
  </QuoteSheet>
</template>
