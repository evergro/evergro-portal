<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "@/components/AppButton.vue";
import AppCard from "@/components/AppCard.vue";
import AppIcon from "@/components/AppIcon.vue";
import BeforeAfter from "@/components/BeforeAfter.vue";
import BirthdayMonthCard from "./BirthdayMonthCard.vue";
import MemberOfferDialog from "./MemberOfferDialog.vue";
import OpenQuoteCard from "./OpenQuoteCard.vue";
import PaymentAlertCard from "./PaymentAlertCard.vue";
import SaveCardCard from "./SaveCardCard.vue";
import VisitHoldCard from "@/components/VisitHoldCard.vue";
import InstallCard from "@/features/install/InstallCard.vue";
import NotificationBell from "@/features/notifications/NotificationBell.vue";
import PushPromptCard from "@/features/notifications/PushPromptCard.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { useDismissHomeGuide, useHome } from "@/data/useHome";
import { useReferral } from "@/data/useReferral";
import AsyncState from "@/components/AsyncState.vue";
import CustomerLine from "@/components/CustomerLine.vue";
import AccountMenu from "@/components/AccountMenu.vue";
import { isPromptSnoozed } from "./cardPrompt";
import { getProgressText } from "@/features/schedule/visitStatus";
import { getGreeting } from "./greeting";
import { getHomeAlert } from "./homeAlert";

const home = useHome();
// Picked once per visit to Home, so it does not change while the customer reads the page
const greeting = getGreeting();
const nextVisit = computed(() => home.data?.nextVisit);
const lastVisit = computed(() => home.data?.lastVisit);
const notice = computed(() => home.data?.notice);
// One card at a time: the payment alert first, and no offers while it shows (spec 073)
const isCardSnoozed = isPromptSnoozed();
const alert = computed(() => getHomeAlert(home.data, isCardSnoozed));
const hasPaymentAlert = computed(() => alert.value === "payment");
// The referral card states the real offer from the referral settings, never a made-up amount (spec 041)
const referral = useReferral();
const referralText = computed(() => {
  const data = referral.data;
  if (!data?.percentPerFriend) return "Share Evergro with a friend. Their first cut is free.";
  return `Each friend with an active plan takes ${data.percentPerFriend}% off your visits, up to ${data.maxPercent}%. Their first cut is free.`;
});
const dismissGuide = useDismissHomeGuide();
const isClosed = ref(false);
const items = [
  { id: "account", label: "Account created", to: "/portal/account/profile" },
  { id: "profile", label: "Add your mobile number", to: "/portal/account/profile" },
  { id: "property", label: "Drop your pin and measure your lawn", to: "/portal/account/properties" },
  { id: "accessNotes", label: "Add gate or access notes", to: "/portal/account/properties" },
  { id: "card", label: "Add your payment card", to: "/portal/account/payments" },
  { id: "billingDay", label: "Choose your billing day", to: "/portal/account/payments" },
  { id: "contact", label: "Choose how we contact you", to: "/portal/account/notifications" },
] as const;
const checklist = computed(() =>
  items.filter((item) => home.data?.checklist[item.id] !== null).map((item) => ({ ...item, done: !!home.data?.checklist[item.id] })),
);
const progress = computed(() => Math.round((checklist.value.filter((i) => i.done).length / checklist.value.length) * 100));
const isChecklistShown = computed(() => !!home.data?.isGuideShown && !isClosed.value);

// Hidden at once, then remembered for this person on the server, so another device keeps it closed
function dismissWelcome() {
  isClosed.value = true;
  dismissGuide.submit().catch(() => undefined);
}
</script>

<template>
  <div class="mx-auto max-w-6xl px-4 pt-8 md:px-8 md:pt-10">
    <AsyncState :resource="home">
      <div v-if="home.data" class="mb-7 flex items-center justify-between">
        <div>
          <p class="text-sm font-bold text-primary/50" data-testid="greeting">{{ greeting }}</p>
          <h1 class="mt-1 text-3xl font-black tracking-tight text-primary md:text-4xl">Hi {{ home.data.firstName }}</h1>
          <CustomerLine class="mt-1 md:hidden" />
        </div>
        <div class="flex items-center gap-3 md:hidden">
          <NotificationBell variant="header" />
          <AccountMenu variant="avatar" />
        </div>
      </div>
    </AsyncState>

    <AppCard v-if="isChecklistShown" data-testid="checklist" class="mb-5 !border-0 !bg-primary text-white">
      <div class="flex items-start justify-between gap-3">
        <div>
          <p class="text-xs font-extrabold tracking-[0.16em] text-accent uppercase">Welcome, {{ home.data?.firstName }}</p>
          <p class="mt-1 text-xl font-black">Finish setting up your account</p>
        </div>
        <button type="button" class="grid size-11 shrink-0 place-items-center rounded-full bg-white/10" aria-label="Dismiss" @click="dismissWelcome"><AppIcon name="close" :size="18" /></button>
      </div>
      <div class="mt-4 h-2 overflow-hidden rounded-full bg-white/15"><div class="h-full rounded-full bg-accent transition-all duration-700" :style="{ width: `${progress}%` }" /></div>
      <ul class="mt-3 divide-y divide-white/10">
        <li v-for="item in checklist" :key="item.id">
          <router-link :to="item.to" :data-testid="`checklist-${item.id}`" :data-done="item.done" class="flex min-h-12 items-center gap-3 text-sm font-bold">
            <span class="grid size-6 place-items-center rounded-full" :class="item.done ? 'bg-accent text-primary' : 'border-2 border-white/30'"><AppIcon v-if="item.done" name="check" :size="13" /></span>
            <span class="flex-1" :class="item.done ? 'text-white/60' : ''">{{ item.label }}</span>
            <AppIcon v-if="!item.done" name="chevron" :size="16" class="text-white/50" />
          </router-link>
        </li>
      </ul>
    </AppCard>

    <PaymentAlertCard v-if="hasPaymentAlert" :alert="home.data!.paymentAlert!" :is-on-hold="home.data!.isOnHold" />

    <VisitHoldCard v-if="alert === 'hold'" class="mb-5" hold="active" />

    <SaveCardCard :prompt="alert === 'card' ? home.data!.cardPrompt : null" />

    <InstallCard v-if="home.data && !isChecklistShown && !hasPaymentAlert" />
    <PushPromptCard v-if="home.data && !hasPaymentAlert" />

    <MemberOfferDialog :is-blocked="isChecklistShown || hasPaymentAlert || !home.data" />

    <OpenQuoteCard :quote="alert === 'quote' ? home.data!.openQuote : null" />

    <BirthdayMonthCard :birthday-month="alert === 'birthday' ? home.data!.birthdayMonth : null" />

    <AppCard v-if="notice && alert === 'notice'" data-testid="visit-notice" class="mb-5 !border-accent/50 !bg-accent-soft">
      <div class="flex gap-3">
        <span class="mt-0.5 grid size-9 shrink-0 place-items-center rounded-xl bg-accent text-primary"><AppIcon name="clock" :size="19" /></span>
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <p class="font-extrabold text-primary">Your visit was {{ notice.status === "Skipped" ? "skipped" : "rescheduled" }}</p>
            <StatusBadge :status="notice.status" />
          </div>
          <p v-if="notice.status === 'Skipped'" class="mt-1 text-sm leading-6 text-primary/70">
            Your visit of <strong class="text-primary">{{ notice.date }}</strong> was skipped. {{ notice.reason }}
          </p>
          <p v-else class="mt-1 text-sm leading-6 text-primary/70">
            Your visit of <strong class="text-primary">{{ notice.date }}</strong> moved to
            <router-link :to="`/portal/schedule/${notice.newVisitId}`" class="font-bold text-primary underline">{{ notice.newDate }}</router-link>. {{ notice.reason }}
          </p>
        </div>
      </div>
    </AppCard>

    <div class="grid gap-5 md:grid-cols-2">
      <AppCard v-if="nextVisit?.hold" data-testid="next-visit">
        <div class="flex items-start justify-between gap-3">
          <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Next visit</p>
          <StatusBadge status="On hold" />
        </div>
        <p class="mt-4 text-xl font-black text-primary">{{ nextVisit.date }}</p>
        <p class="mt-1 text-sm leading-6 text-primary/65">{{ nextVisit.service }} · {{ nextVisit.property }}</p>
      </AppCard>
      <AppCard v-else-if="nextVisit" data-testid="next-visit" class="overflow-hidden !border-0 !bg-gradient-to-br !from-primary !to-emerald-900 text-white">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs font-bold tracking-widest text-white/55 uppercase">Next visit</p>
            <p class="mt-4 text-2xl font-black">{{ nextVisit.date }}</p>
            <p class="mt-1 text-sm text-white/70" data-testid="next-visit-time">{{ getProgressText(nextVisit) ?? nextVisit.timeWindow }}</p>
          </div>
          <span class="grid size-11 place-items-center rounded-2xl bg-white/10"><AppIcon name="calendar" /></span>
        </div>
        <div class="mt-7 border-t border-white/12 pt-5">
          <p class="font-bold">{{ nextVisit.service }}</p>
          <p class="mt-1 text-sm leading-6 text-white/60">{{ nextVisit.property }}</p>
        </div>
      </AppCard>
      <AppCard v-else-if="home.data" data-testid="next-visit">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Next visit</p>
            <p class="mt-4 text-xl font-black text-primary">Nothing booked yet</p>
            <p class="mt-1 text-sm leading-6 text-primary/65">Your next visit shows here as soon as it is on the schedule.</p>
          </div>
          <span class="grid size-11 shrink-0 place-items-center rounded-2xl bg-accent-soft text-primary"><AppIcon name="calendar" /></span>
        </div>
      </AppCard>

      <AppCard v-if="!hasPaymentAlert" class="relative overflow-hidden !bg-accent-soft">
        <div class="absolute -top-8 -right-7 size-28 rounded-full bg-accent/35" />
        <span class="grid size-11 place-items-center rounded-2xl bg-accent text-primary"><AppIcon name="gift" /></span>
        <p class="mt-5 text-xl font-black text-primary">Good lawns grow together.</p>
        <p class="mt-2 text-sm leading-6 text-primary/65" data-testid="home-referral-text">{{ referralText }}</p>
        <router-link to="/portal/account/refer" class="mt-5 block">
          <AppButton>Refer a friend</AppButton>
        </router-link>
      </AppCard>
    </div>

    <AppCard v-if="lastVisit" data-testid="last-visit" class="mt-5">
      <div class="mb-4 flex items-end justify-between gap-4">
        <div>
          <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Last visit</p>
          <p class="mt-1 text-lg font-extrabold text-primary">{{ lastVisit.date }}</p>
        </div>
        <StatusBadge :status="lastVisit.status" />
      </div>
      <BeforeAfter v-if="lastVisit.beforePhoto && lastVisit.afterPhoto" :before="lastVisit.beforePhoto" :after="lastVisit.afterPhoto" />
      <p v-if="lastVisit.summary" class="mt-4 text-sm leading-6 text-stone-600">{{ lastVisit.summary }}</p>
    </AppCard>
    <AppCard v-else-if="home.data" data-testid="last-visit" class="mt-5">
      <p class="text-xs font-bold tracking-widest text-primary/45 uppercase">Last visit</p>
      <p class="mt-1 text-lg font-extrabold text-primary">No visits yet</p>
      <p class="mt-1 text-sm leading-6 text-primary/65">After the crew's first visit, you'll see what they did here.</p>
    </AppCard>
  </div>
</template>
