<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import ThumbPage from "@/components/ThumbPage.vue";
import ToastMessage from "@/components/ToastMessage.vue";
import { getFriendBadgeClass, getFriendNote, getReferralLink, getRemainingFriends, getSmsShareUrl, getWhatsAppShareUrl, shareReferral, useReferral } from "@/data/useReferral";
import { copyText } from "@/services/clipboard";

const resource = useReferral();
const referral = computed(() => resource.data ?? undefined);
const toast = ref("");
// Shown only when a copy failed: the link, selected, so the person can copy it by hand
const manualLink = ref("");
const manualLinkField = ref<HTMLInputElement>();

const remaining = computed(() => (referral.value ? getRemainingFriends(referral.value) : 0));
const RADIUS = 52;
const circumference = 2 * Math.PI * RADIUS;
const dash = computed(() => circumference * Math.min(1, (referral.value?.currentPercent ?? 0) / (referral.value?.maxPercent || 1)));

function flash(message: string) {
  toast.value = message;
  window.setTimeout(() => (toast.value = ""), 2000);
}
async function copy() {
  if (await copyText(referral.value?.code ?? "")) flash("Referral code copied");
  else showManualCopy(referral.value?.code ?? "");
}
async function share() {
  if (!referral.value) return;
  const result = await shareReferral(referral.value);
  if (result === "copied") flash("Referral link copied");
  if (result === "failed") showManualCopy(getReferralLink(referral.value));
}
async function showManualCopy(text: string) {
  manualLink.value = text;
  await nextTick();
  manualLinkField.value?.focus();
  manualLinkField.value?.select();
}
</script>

<template>
  <ThumbPage v-if="referral" max-width="max-w-xl">
    <div class="space-y-4">
      <AppCard class="text-center">
        <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Your discount</p>
        <div class="relative mx-auto mt-4 size-36">
          <svg viewBox="0 0 128 128" class="size-full -rotate-90">
            <circle cx="64" cy="64" :r="RADIUS" fill="none" class="stroke-primary-soft" stroke-width="12" />
            <circle cx="64" cy="64" :r="RADIUS" fill="none" class="stroke-primary transition-all duration-700" stroke-width="12" stroke-linecap="round" :stroke-dasharray="`${dash} ${circumference}`" />
          </svg>
          <div class="absolute inset-0 grid place-content-center">
            <p data-testid="refer-percent" class="text-4xl font-black text-primary">{{ referral.currentPercent }}%</p>
            <p class="text-xs text-primary/50">off your visits</p>
          </div>
        </div>
        <p class="mt-4 font-extrabold text-primary">{{ remaining ? `${remaining} more friends for ${referral.maxPercent}% off` : `You get ${referral.maxPercent}% off` }}</p>
        <p class="mt-1 text-xs text-stone-500">Each friend who is active adds {{ referral.percentPerFriend }}% off your standard visit.</p>
      </AppCard>

      <div>
        <p class="mb-2 px-1 text-xs font-bold tracking-widest text-primary/45 uppercase">People you’ve referred</p>
        <AppCard class="!py-1">
          <p v-if="!referral.referrals.length" class="py-4 text-center text-sm text-stone-500">No friends yet. Share your code to get started.</p>
          <div v-for="person in referral.referrals" :key="person.name" data-testid="refer-friend" class="flex min-h-16 items-center gap-3 border-b border-stone-100 py-3 last:border-0">
            <span class="grid size-10 place-items-center rounded-full bg-primary-soft text-sm font-black text-primary">{{ person.name[0] }}</span>
            <div class="flex-1"><p class="font-bold text-primary">{{ person.name }}</p><p class="text-xs text-stone-500">{{ person.month }}</p></div>
            <div class="shrink-0 text-right">
              <span class="rounded-full px-2.5 py-1 text-xs font-bold" :class="getFriendBadgeClass(person.status)">{{ person.status }}</span>
              <p class="mt-1 text-xs text-stone-500">{{ person.percent ? `+${person.percent}%` : getFriendNote(person.status) }}</p>
            </div>
          </div>
        </AppCard>
      </div>

      <div class="rounded-3xl bg-primary-soft p-4">
        <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Your referral code</p>
        <div class="mt-2 flex gap-2">
          <p class="flex min-h-12 flex-1 items-center rounded-2xl bg-white px-4 font-mono font-bold tracking-wider text-primary">{{ referral.code }}</p>
          <button type="button" class="grid size-12 place-items-center rounded-2xl bg-primary text-white" aria-label="Copy code" @click="copy"><AppIcon name="copy" :size="18" /></button>
        </div>
        <p class="mt-2 text-xs text-stone-500">Share this code. A new neighbour’s first cut is free, unless the lawn needs a clean-up first.</p>
      </div>
      <div data-testid="refer-terms" class="rounded-3xl border border-primary/8 bg-white p-4 text-xs leading-5 text-stone-600">
        <p class="font-bold text-primary">How it works</p>
        <ul class="mt-1 list-disc space-y-1 pl-4">
          <li>The discount is on your standard visit (mow, edge and blow). Add-ons such as weed control and fertiliser are not discounted.</li>
          <li>A friend counts once they have an active plan and have paid an invoice. It is paused while one of their invoices is overdue and returns when they pay.</li>
          <li>It adds up to {{ referral.maxPercent }}% and shows on your next invoice. For homes, not businesses.</li>
        </ul>
      </div>
      <div class="space-y-2">
        <button type="button" class="flex min-h-14 w-full items-center justify-center gap-2 rounded-2xl bg-accent font-extrabold text-primary active:scale-[0.98]" @click="share"><AppIcon name="arrow" :size="18" />Share your referral link</button>
        <div v-if="manualLink" data-testid="refer-manual-copy" class="rounded-2xl border border-primary/10 bg-white p-3">
          <label for="refer-manual-link" class="text-xs font-bold text-primary">Press and hold to copy</label>
          <input id="refer-manual-link" ref="manualLinkField" :value="manualLink" readonly class="mt-1 min-h-12 w-full rounded-xl border-primary/15 bg-primary-soft px-3 font-mono text-sm text-primary" @focus="($event.target as HTMLInputElement).select()" />
        </div>
        <div class="grid grid-cols-2 gap-2">
          <a data-testid="refer-whatsapp" :href="getWhatsAppShareUrl(referral)" target="_blank" rel="noopener" class="flex min-h-14 items-center justify-center gap-2 rounded-2xl border border-primary/15 bg-white font-bold text-primary"><AppIcon name="message" :size="18" />WhatsApp</a>
          <a data-testid="refer-sms" :href="getSmsShareUrl(referral)" class="flex min-h-14 items-center justify-center gap-2 rounded-2xl border border-primary/15 bg-white font-bold text-primary"><AppIcon name="phone" :size="18" />SMS</a>
        </div>
      </div>
    </div>
    <ToastMessage :message="toast" />
  </ThumbPage>
</template>
