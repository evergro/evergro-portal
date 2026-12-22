<script setup lang="ts">
import { Dialog } from "frappe-ui";
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import AppIcon from "@/components/AppIcon.vue";
import { useMemberOffer, useMemberOfferPreview, useRespondToMemberOffer } from "@/data/useMemberOffer";
import { formatRand } from "@/data/useOfferFlow";
import { formatStartDate } from "@/features/account/properties/price";

// A popup, never a card or a menu item: once for each customer and offer, with Not now and one clear action (spec 025),
// in the brand's own look (spec 049 Decision 13). `isBlocked` keeps it away while the first-login guide is open.
// Yes first shows what changes (spec 033); a once-off deal asks its day; money due now is paid in the portal's own
// checkout, and with nothing due the popup says what changes on the next invoice (spec 049 Decision 14).
const props = defineProps<{ isBlocked: boolean }>();
const router = useRouter();
const offer = useMemberOffer();
const respond = useRespondToMemberOffer();
const preview = useMemberOfferPreview();
const step = ref<"offer" | "confirm" | "done">("offer");
const propertyId = ref("");
const day = ref("");
const isClosed = ref(false);
const isOpen = computed({
  get: () => !!offer.data && !props.isBlocked && !isClosed.value,
  set: (value: boolean) => {
    if (!value) close();
  },
});
const properties = computed(() => offer.data?.properties ?? []);
const changesPlan = computed(() => !!offer.data?.deals.length && properties.value.length > 0);
const startDates = computed(() => preview.data?.startDates ?? []);
const canAccept = computed(() => !!preview.data && !!propertyId.value && !respond.loading && (!startDates.value.length || !!day.value));
const acceptText = computed(() => (preview.data?.amountNow ? `Yes, pay ${formatRand(preview.data.amountNow)}` : "Yes, add it"));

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
  day.value = "";
  preview.submit({ campaign: offer.data?.id, property_id: id }).catch(() => undefined);
}

async function accept() {
  if (!offer.data) return;
  const result = await respond.submit({ campaign: offer.data.id, action: "accepted", property_id: propertyId.value, day: day.value || undefined });
  if (result?.invoice) {
    isClosed.value = true;
    void router.push({ path: "/portal/account/payments/checkout", query: { invoice: result.invoice } });
    return;
  }
  step.value = "done";
}

function seePlan() {
  isClosed.value = true;
  void router.push(`/portal/account/properties/${propertyId.value}`);
}

const secondary = "mt-1 min-h-11 w-full text-sm font-bold text-white/65 hover:text-white";
const primary = "flex min-h-14 w-full items-center justify-center rounded-2xl bg-accent px-4 font-extrabold text-primary transition active:scale-[0.98] disabled:opacity-50 motion-reduce:transition-none";
const choice = "flex min-h-12 w-full items-center rounded-2xl border px-4 py-2 text-left text-sm font-bold transition";
</script>

<template>
  <Dialog v-if="offer.data" v-model:open="isOpen" size="sm" bare>
    <section class="relative overflow-hidden bg-primary p-6 pb-10 text-white" :aria-label="offer.data.headline">
      <svg class="pointer-events-none absolute -right-10 -bottom-12 w-64 opacity-60" viewBox="0 0 200 100" fill="none" aria-hidden="true"><path d="M0 70C50 20 100 90 200 30" stroke="#E5D403" stroke-width="6" stroke-linecap="round" /></svg>
      <button type="button" class="absolute top-3 right-3 z-10 grid size-11 place-items-center rounded-full bg-white/10 hover:bg-white/20" aria-label="Close offer" @click="close"><AppIcon name="close" :size="20" /></button>

      <div v-if="step === 'offer'" class="relative" data-testid="member-offer">
        <span class="grid size-14 place-items-center rounded-2xl bg-accent text-primary"><AppIcon name="gift" :size="26" /></span>
        <p class="mt-5 text-sm font-extrabold text-accent">{{ offer.data.name }}</p>
        <h2 class="mt-1 text-4xl leading-[0.95] font-black tracking-tight uppercase">{{ offer.data.headline }}</h2>
        <p v-if="offer.data.rewardLabel" class="mt-3 inline-block rounded-xl bg-accent px-3 py-1 text-lg font-black text-primary" data-testid="member-offer-reward">{{ offer.data.rewardLabel }}</p>
        <p v-if="offer.data.offerText" class="mt-3 text-sm leading-6 whitespace-pre-line text-white/75">{{ offer.data.offerText }}</p>
        <ul v-if="offer.data.deals.length" class="mt-3 space-y-1 text-sm font-bold text-white">
          <li v-for="deal in offer.data.deals" :key="deal" class="flex items-start gap-2"><AppIcon name="check" :size="16" class="mt-0.5 shrink-0 text-accent" />{{ deal }}</li>
        </ul>
        <button type="button" :class="[primary, 'mt-6']" data-testid="member-offer-accept" @click="choose">{{ offer.data.callToAction }}</button>
        <button type="button" :class="secondary" data-testid="member-offer-dismiss" @click="answer('dismissed')">Maybe later</button>
      </div>

      <div v-else-if="step === 'confirm'" class="relative" data-testid="member-offer-confirm">
        <h2 class="pr-12 text-2xl leading-tight font-black">{{ offer.data.headline }}</h2>
        <div v-if="properties.length > 1" class="mt-4 space-y-2">
          <p class="text-sm font-bold text-white/80">Which property is it for?</p>
          <button
            v-for="property in properties"
            :key="property.id"
            type="button"
            :class="[choice, propertyId === property.id ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7 hover:bg-white/12']"
            data-testid="member-offer-property"
            @click="showPreview(property.id)"
          >{{ property.address }}</button>
        </div>
        <div v-if="preview.data && propertyId" class="mt-4 text-sm leading-6 text-white/80" data-testid="member-offer-preview">
          <p v-if="preview.data.isByHand">This plan is changed by our team. Say yes and we will phone you to set it up.</p>
          <template v-else-if="preview.data.hasChange">
            <p v-if="preview.data.added.length">We add {{ preview.data.added.join(", ") }} to your plan.</p>
            <template v-if="preview.data.perMonthAfter != null && (preview.data.added.length || preview.data.perMonthAfter !== preview.data.perMonthBefore)">
              <p class="mt-2 text-2xl font-black text-white" data-testid="member-offer-price">{{ formatRand(preview.data.perMonthAfter) }} a month</p>
              <p>Now {{ formatRand(preview.data.perMonthBefore ?? 0) }} a month. The deal comes off your next invoice.</p>
            </template>
            <p v-for="row in preview.data.onceOff" :key="row.name" class="mt-2 flex items-baseline justify-between gap-3 font-bold text-white" data-testid="member-offer-once-off">
              <span>{{ row.name }}</span><span>{{ row.amount ? formatRand(row.amount) : "Free" }}</span>
            </p>
          </template>
          <p v-else>Your plan already has this.</p>
        </div>
        <fieldset v-if="startDates.length" class="mt-4">
          <legend class="text-sm font-bold text-white/80">Which day should we come?</legend>
          <div class="mt-2 grid grid-cols-2 gap-2">
            <label v-for="date in startDates" :key="date" :class="[choice, 'cursor-pointer justify-center text-center', day === date ? 'border-accent bg-accent text-primary' : 'border-white/15 bg-white/7']">
              <input v-model="day" type="radio" name="member-offer-day" :value="date" class="sr-only" :data-testid="`member-offer-day-${date}`" />{{ formatStartDate(date) }}
            </label>
          </div>
          <p class="mt-2 text-xs leading-5 text-white/60">Public holidays are left out.</p>
        </fieldset>
        <p v-if="preview.data?.amountNow" class="mt-3 text-xs leading-5 text-white/60">You pay now in the secure checkout, with your saved card or a new one.</p>
        <p v-if="respond.error" class="mt-3 text-sm font-bold text-accent">We could not do that. Please try again.</p>
        <button type="button" :class="[primary, 'mt-6']" :disabled="!canAccept" data-testid="member-offer-confirm-accept" @click="accept">{{ acceptText }}</button>
        <button type="button" :class="secondary" data-testid="member-offer-dismiss" @click="answer('dismissed')">Not now</button>
      </div>

      <div v-else class="relative" data-testid="member-offer-done">
        <span class="grid size-14 place-items-center rounded-2xl bg-accent text-primary"><AppIcon name="check" :size="26" /></span>
        <h2 class="mt-5 text-3xl leading-none font-black uppercase">Done</h2>
        <p class="mt-3 text-sm leading-6 text-white/80">
          <template v-if="respond.data?.isByHand">Our team will phone you to set it up.</template>
          <template v-else-if="respond.data?.onceOff.length && respond.data.added.length === 0">We'll do it on {{ formatStartDate(day) }}. Nothing to pay.</template>
          <template v-else-if="respond.data?.hasChange && respond.data.perMonthAfter != null">From your next invoice your plan is {{ formatRand(respond.data.perMonthAfter) }} a month, and the deal comes off that invoice.</template>
          <template v-else-if="respond.data?.hasChange">The deal comes off your next invoice.</template>
          <template v-else>Your plan already has this.</template>
        </p>
        <button type="button" :class="[primary, 'mt-6']" data-testid="member-offer-see-plan" @click="seePlan">See my plan</button>
        <button type="button" :class="secondary" data-testid="member-offer-close" @click="isClosed = true">Close</button>
      </div>
    </section>
  </Dialog>
</template>
