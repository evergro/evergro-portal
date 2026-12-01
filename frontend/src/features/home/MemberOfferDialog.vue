<script setup lang="ts">
import { Dialog } from "frappe-ui";
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import { useMemberOffer, useRespondToMemberOffer } from "@/data/useMemberOffer";

// A popup, never a card or a menu item: once for each customer and offer, with Not now and one clear action (spec 025).
// `isBlocked` keeps it away while the first-login guide is open: one thing at a time, the guide first.
const props = defineProps<{ isBlocked: boolean }>();
const offer = useMemberOffer();
const respond = useRespondToMemberOffer();
const isClosed = ref(false);
const isOpen = computed({
  get: () => !!offer.data && !props.isBlocked && !isClosed.value,
  set: (value: boolean) => {
    if (!value) answer("dismissed");
  },
});

function answer(action: "accepted" | "dismissed") {
  if (!offer.data) return;
  isClosed.value = true;
  respond.submit({ campaign: offer.data.id, action }).catch(() => undefined);
}
</script>

<template>
  <Dialog v-if="offer.data" v-model="isOpen" :options="{ title: offer.data.headline, size: 'md' }">
    <template #body-content>
      <div data-testid="member-offer">
        <p v-if="offer.data.rewardLabel" class="inline-block rounded-xl bg-accent px-3 py-1 text-lg font-black text-primary" data-testid="member-offer-reward">{{ offer.data.rewardLabel }}</p>
        <p v-if="offer.data.offerText" class="mt-3 text-sm leading-6 whitespace-pre-line text-stone-600">{{ offer.data.offerText }}</p>
        <ul v-if="offer.data.deals.length" class="mt-3 space-y-1 text-sm font-bold text-primary">
          <li v-for="deal in offer.data.deals" :key="deal">{{ deal }}</li>
        </ul>
        <div class="mt-6 flex gap-3">
          <AppButton variant="secondary" data-testid="member-offer-dismiss" @click="answer('dismissed')">Not now</AppButton>
          <AppButton data-testid="member-offer-accept" @click="answer('accepted')">{{ offer.data.callToAction }}</AppButton>
        </div>
      </div>
    </template>
  </Dialog>
</template>
