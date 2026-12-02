<script setup lang="ts">
import { Dialog } from "frappe-ui";
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import { useMemberOffer, useMemberOfferPreview, useRespondToMemberOffer } from "@/data/useMemberOffer";
import { formatRand } from "@/data/useOfferFlow";

// A popup, never a card or a menu item: once for each customer and offer, with Not now and one clear action (spec 025).
// `isBlocked` keeps it away while the first-login guide is open: one thing at a time, the guide first.
// Accepting changes the plan by itself, so the popup first shows the new monthly price and asks Yes, add it (spec 033).
const props = defineProps<{ isBlocked: boolean }>();
const offer = useMemberOffer();
const respond = useRespondToMemberOffer();
const preview = useMemberOfferPreview();
const step = ref<"offer" | "confirm" | "done">("offer");
const propertyId = ref("");
const isClosed = ref(false);
const isOpen = computed({
  get: () => !!offer.data && !props.isBlocked && !isClosed.value,
  set: (value: boolean) => {
    if (!value) close();
  },
});
const properties = computed(() => offer.data?.properties ?? []);
const changesPlan = computed(() => !!offer.data?.deals.length && properties.value.length > 0);

function close() {
  if (step.value === "done") isClosed.value = true;
  else answer("dismissed");
}

function answer(action: "accepted" | "dismissed") {
  if (!offer.data) return;
  isClosed.value = true;
  respond.submit({ campaign: offer.data.id, action }).catch(() => undefined);
}

function choose() {
  if (!changesPlan.value) return answer("accepted");
  step.value = "confirm";
  if (properties.value.length === 1) showPreview(properties.value[0].id);
}

function showPreview(id: string) {
  propertyId.value = id;
  preview.submit({ campaign: offer.data?.id, property_id: id }).catch(() => undefined);
}

async function accept() {
  if (!offer.data) return;
  await respond.submit({ campaign: offer.data.id, action: "accepted", property_id: propertyId.value });
  step.value = "done";
}
</script>

<template>
  <Dialog v-if="offer.data" v-model:open="isOpen" :title="offer.data.headline" size="md">
      <div v-if="step === 'offer'" data-testid="member-offer">
        <p v-if="offer.data.rewardLabel" class="inline-block rounded-xl bg-accent px-3 py-1 text-lg font-black text-primary" data-testid="member-offer-reward">{{ offer.data.rewardLabel }}</p>
        <p v-if="offer.data.offerText" class="mt-3 text-sm leading-6 whitespace-pre-line text-stone-600">{{ offer.data.offerText }}</p>
        <ul v-if="offer.data.deals.length" class="mt-3 space-y-1 text-sm font-bold text-primary">
          <li v-for="deal in offer.data.deals" :key="deal">{{ deal }}</li>
        </ul>
        <div class="mt-6 flex gap-3">
          <AppButton variant="secondary" data-testid="member-offer-dismiss" @click="answer('dismissed')">Not now</AppButton>
          <AppButton data-testid="member-offer-accept" @click="choose">{{ offer.data.callToAction }}</AppButton>
        </div>
      </div>

      <div v-else-if="step === 'confirm'" data-testid="member-offer-confirm">
        <div v-if="properties.length > 1" class="space-y-2">
          <p class="text-sm font-bold text-primary">Which property is it for?</p>
          <button
            v-for="property in properties"
            :key="property.id"
            type="button"
            class="block min-h-12 w-full rounded-2xl border-2 px-4 py-3 text-left text-sm font-bold"
            :class="propertyId === property.id ? 'border-primary bg-accent-soft text-primary' : 'border-stone-200 text-stone-600'"
            data-testid="member-offer-property"
            @click="showPreview(property.id)"
          >
            {{ property.address }}
          </button>
        </div>
        <div v-if="preview.data && propertyId" class="mt-4" data-testid="member-offer-preview">
          <template v-if="preview.data.isByHand">
            <p class="text-sm leading-6 text-stone-600">This plan is changed by our team. Say yes and we will phone you to set it up.</p>
          </template>
          <template v-else-if="preview.data.hasChange">
            <p v-if="preview.data.added.length" class="text-sm text-stone-600">We add {{ preview.data.added.join(", ") }} to your plan.</p>
            <p class="mt-2 text-lg font-black text-primary" data-testid="member-offer-price">{{ formatRand(preview.data.perMonthAfter) }} a month</p>
            <p class="text-sm text-stone-500">Now {{ formatRand(preview.data.perMonthBefore) }} a month. The deal comes off your next invoice.</p>
          </template>
          <p v-else class="text-sm leading-6 text-stone-600">Your plan already has this.</p>
        </div>
        <p v-if="respond.error" class="mt-3 text-sm font-bold text-red-700">We could not change your plan. Please try again.</p>
        <div class="mt-6 flex gap-3">
          <AppButton variant="secondary" data-testid="member-offer-dismiss" @click="answer('dismissed')">Not now</AppButton>
          <AppButton :disabled="!preview.data || !propertyId || respond.loading" data-testid="member-offer-confirm-accept" @click="accept">Yes, add it</AppButton>
        </div>
      </div>

      <div v-else data-testid="member-offer-done">
        <p class="text-lg font-black text-primary">Done</p>
        <p class="mt-2 text-sm leading-6 text-stone-600">
          <template v-if="respond.data?.isByHand">Our team will phone you to set it up.</template>
          <template v-else-if="respond.data?.hasChange">Your plan is now {{ formatRand(respond.data.perMonthAfter) }} a month. The deal comes off your next invoice.</template>
          <template v-else>Your plan already has this.</template>
        </p>
        <div class="mt-6 flex"><AppButton data-testid="member-offer-close" @click="isClosed = true">Close</AppButton></div>
      </div>
  </Dialog>
</template>
