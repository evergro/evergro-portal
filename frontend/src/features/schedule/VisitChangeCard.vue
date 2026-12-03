<script setup lang="ts">
import { Dialog } from "frappe-ui";
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import ConfirmDialog from "@/components/ConfirmDialog.vue";
import { useRequestReschedule, useSkipVisit } from "@/data/useVisits";
import type { Visit } from "@/types";

// Skip and Ask to move (spec 042). The server says what is allowed now; this card only shows it.
const props = defineProps<{ visit: Visit }>();
const skip = useSkipVisit();
const move = useRequestReschedule();
const isSkipOpen = ref(false);
const isMoveOpen = ref(false);
const pickedDate = ref("");
const note = ref("");

const request = computed(() => props.visit.request);
const isWaiting = computed(() => request.value?.state === "Reschedule requested");
const isDeclined = computed(() => request.value?.state === "Reschedule declined" && props.visit.status === "Upcoming");
const isTooLateToMove = computed(() => props.visit.canSkip && !props.visit.canReschedule && !isWaiting.value);
const intro = computed(() =>
  props.visit.canReschedule
    ? "Away, or planning something on the lawn? Ask us to move it to another weekday, or skip it."
    : "Away, or planning something on the lawn? You can skip this visit.",
);
const errorText = (error: unknown) =>
  error ? ((error as { messages?: string[] }).messages?.[0] ?? "Something went wrong. Please try again.") : "";

function openMove() {
  pickedDate.value = "";
  note.value = "";
  move.error = null;
  isMoveOpen.value = true;
}

async function confirmSkip() {
  await skip.submit({ visit_id: props.visit.id }).catch(() => undefined);
  isSkipOpen.value = false;
}

async function sendMove() {
  const sent = await move
    .submit({ visit_id: props.visit.id, date: pickedDate.value, note: note.value })
    .catch(() => undefined);
  if (sent) isMoveOpen.value = false;
}
</script>

<template>
  <AppCard v-if="isWaiting" class="!border-accent/50 !bg-accent-soft" data-testid="visit-request-waiting">
    <p class="flex items-center gap-2 text-sm font-extrabold text-primary"><AppIcon name="clock" :size="16" />Waiting for us to confirm</p>
    <p class="mt-2 text-sm leading-6 text-primary/75">
      You asked to move this visit to <strong class="text-primary">{{ request?.requestedDate }}</strong>. We’ll let you know here. Until then the crew still comes on the date above.
    </p>
    <p v-if="request?.note" class="mt-2 text-sm leading-6 text-primary/60">Your note: {{ request.note }}</p>
  </AppCard>

  <AppCard v-if="isDeclined" data-testid="visit-request-declined">
    <p class="text-sm font-extrabold text-primary">We couldn’t move this visit</p>
    <p class="mt-2 text-sm leading-6 text-stone-700">{{ request?.declineReason }}</p>
    <p class="mt-2 text-sm leading-6 text-stone-500">The crew comes on the date above.</p>
  </AppCard>

  <AppCard v-if="visit.canSkip || visit.canReschedule" data-testid="visit-change">
    <p class="text-sm font-extrabold text-primary">Change this visit</p>
    <p class="mt-1 text-sm leading-6 text-stone-500">{{ intro }}</p>
    <p v-if="isTooLateToMove" class="mt-2 text-sm leading-6 text-stone-500" data-testid="visit-change-too-late">It’s too close to the visit to move it. You can still skip it.</p>
    <div class="mt-4 flex flex-col gap-3 sm:flex-row">
      <AppButton v-if="visit.canReschedule" variant="secondary" data-testid="visit-move" @click="openMove">
        <AppIcon name="calendar" :size="16" />Ask to move it
      </AppButton>
      <AppButton v-if="visit.canSkip" variant="danger" data-testid="visit-skip" @click="isSkipOpen = true">Skip this visit</AppButton>
    </div>
    <p v-if="skip.error" class="mt-3 text-sm font-bold text-red-700" role="alert">{{ errorText(skip.error) }}</p>
  </AppCard>

  <ConfirmDialog
    :open="isSkipOpen"
    title="Skip this visit?"
    :message="`The crew won’t come on ${visit.date}. Your price stays the same, and a skipped visit can’t be undone here.`"
    :confirm-label="skip.loading ? 'Skipping…' : 'Skip visit'"
    cancel-label="Keep visit"
    @close="isSkipOpen = false"
    @confirm="confirmSkip"
  />

  <Dialog v-model:open="isMoveOpen" title="Move this visit" size="md">
    <form class="space-y-5" data-testid="visit-move-dialog" @submit.prevent="sendMove">
      <fieldset>
        <legend class="text-sm leading-6 text-stone-600">Pick a weekday. We’ll confirm, or tell you why we can’t.</legend>
        <div class="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
          <label
            v-for="day in visit.rescheduleDates"
            :key="day.isoDate"
            class="flex min-h-12 cursor-pointer items-center gap-3 rounded-2xl border px-4 text-sm font-bold transition"
            :class="pickedDate === day.isoDate ? 'border-primary bg-primary text-white' : 'border-primary/15 text-primary hover:bg-primary-soft'"
          >
            <input v-model="pickedDate" type="radio" name="reschedule-date" :value="day.isoDate" class="sr-only" />
            {{ day.label }}
          </label>
        </div>
      </fieldset>
      <label class="block">
        <span class="text-sm font-bold text-primary">Note (optional)</span>
        <textarea
          v-model="note"
          maxlength="500"
          rows="3"
          class="mt-2 w-full rounded-2xl border border-primary/15 bg-white px-4 py-3 text-base text-stone-700 focus:border-primary focus:ring-0"
          placeholder="Anything we should know?"
        />
      </label>
      <p v-if="move.error" class="text-sm font-bold text-red-700" role="alert">{{ errorText(move.error) }}</p>
      <AppButton type="submit" :disabled="!pickedDate || move.loading" data-testid="visit-move-send">
        {{ move.loading ? "Sending…" : "Ask to move it" }}
      </AppButton>
    </form>
  </Dialog>
</template>
