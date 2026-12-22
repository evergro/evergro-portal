import { createRouter, createWebHistory } from "vue-router";
import { FINISH_SIGN_UP_PATH, shouldFinishSignUp } from "@/data/useCustomers";
import { usePromoFlow } from "@/features/promo/usePromoFlow";
import { isWideScreen } from "@/features/schedule/layout";

const deeper = (title: string) => ({ title, hideTabs: true });

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/portal" },
    { path: "/portal", component: () => import("@/features/home/HomeView.vue") },
    { path: "/portal/schedule", component: () => import("@/features/schedule/ScheduleView.vue") },
    // The same page: a desktop shows the visit beside the list, a phone shows it full screen with Back
    { path: "/portal/schedule/:id", component: () => import("@/features/schedule/ScheduleView.vue"), meta: { ...deeper("Visit details"), splitView: true } },
    { path: "/portal/notifications", component: () => import("@/features/notifications/NotificationsView.vue"), meta: deeper("Notifications") },
    { path: FINISH_SIGN_UP_PATH, component: () => import("@/features/finish/FinishSignUpView.vue"), meta: { bare: true, title: "Finish your sign-up" } },
    { path: "/portal/support", component: () => import("@/features/support/SupportView.vue") },
    { path: "/portal/account", component: () => import("@/features/account/AccountView.vue") },
    { path: "/portal/account/profile", component: () => import("@/features/account/profile/ProfileView.vue"), meta: deeper("Your profile") },
    { path: "/portal/account/password", component: () => import("@/features/account/profile/PasswordView.vue"), meta: deeper("Change password") },
    { path: "/portal/account/payments", component: () => import("@/features/account/payments/PaymentsView.vue"), meta: deeper("Your payments") },
    { path: "/portal/account/payments/transactions", component: () => import("@/features/account/payments/TransactionsView.vue"), meta: deeper("Transactions") },
    { path: "/portal/account/payments/card", component: () => import("@/features/account/payments/CardView.vue"), meta: deeper("Active card") },
    { path: "/portal/account/payments/checkout", component: () => import("@/features/account/payments/CheckoutView.vue"), meta: deeper("Secure payment") },
    // The old plan addresses open the plan on its property
    { path: "/portal/account/plan", component: () => import("@/features/account/plan/PlanRedirect.vue"), meta: deeper("My plan") },
    { path: "/portal/account/plan/pause", component: () => import("@/features/account/plan/PlanRedirect.vue"), props: { action: "pause" }, meta: deeper("My plan") },
    { path: "/portal/account/plan/change", component: () => import("@/features/account/plan/PlanRedirect.vue"), props: { action: "change" }, meta: deeper("My plan") },
    { path: "/portal/account/plan/cancel", component: () => import("@/features/account/plan/PlanRedirect.vue"), props: { action: "cancel" }, meta: deeper("My plan") },
    { path: "/portal/account/refer", component: () => import("@/features/account/ReferView.vue"), meta: deeper("Refer a friend") },
    { path: "/portal/account/properties", component: () => import("@/features/account/properties/PropertiesView.vue"), meta: deeper("My properties") },
    { path: "/portal/account/properties/:id", component: () => import("@/features/account/properties/PropertyView.vue"), meta: deeper("Property details") },
    { path: "/portal/account/properties/:id/pause", component: () => import("@/features/account/plan/PlanAction.vue"), props: { action: "pause" }, meta: deeper("Pause my plan") },
    { path: "/portal/account/properties/:id/change", component: () => import("@/features/account/plan/PlanAction.vue"), props: { action: "change" }, meta: deeper("Change my plan") },
    { path: "/portal/account/properties/:id/cancel", component: () => import("@/features/account/plan/PlanAction.vue"), props: { action: "cancel" }, meta: deeper("Cancel my plan") },
    { path: "/portal/account/properties/:id/measure", component: () => import("@/features/account/properties/measure/MeasureView.vue"), meta: { bare: true, title: "Measure your lawn" } },
    { path: "/portal/account/notifications", component: () => import("@/features/account/notifications/NotificationsView.vue"), meta: deeper("Notification settings") },
    { path: "/portal/account/notifications/email", component: () => import("@/features/account/notifications/ChannelView.vue"), props: { channel: "Email" }, meta: deeper("Email notifications") },
    { path: "/portal/account/notifications/whatsapp", component: () => import("@/features/account/notifications/ChannelView.vue"), props: { channel: "WhatsApp" }, meta: deeper("WhatsApp notifications") },
    { path: "/portal/account/notifications/push", component: () => import("@/features/account/notifications/ChannelView.vue"), props: { channel: "Push" }, meta: deeper("Push notifications") },
    // Offers and promotions live only under /offer (owner, 2026-12-01). The old /promo and /start addresses redirect here.
    { path: "/offer/:campaign", component: () => import("@/features/offer/OfferView.vue"), meta: { bare: true, promo: true } },
    { path: "/offer/:campaign/address", component: () => import("@/features/promo/AddressView.vue"), meta: { bare: true, promo: true } },
    { path: "/offer/:campaign/questions", component: () => import("@/features/promo/QuestionsView.vue"), meta: { bare: true, promo: true, requiresAddress: true } },
    { path: "/offer/:campaign/measure", component: () => import("@/features/promo/MeasureStepView.vue"), meta: { bare: true, promo: true, requiresAddress: true } },
    { path: "/offer/:campaign/plan", component: () => import("@/features/promo/PlanView.vue"), meta: { bare: true, requiresAddress: true } },
    { path: "/offer/:campaign/details", component: () => import("@/features/promo/DetailsView.vue"), meta: { bare: true, promo: true, requiresAddress: true } },
    { path: "/offer/:campaign/start", component: () => import("@/features/promo/StartView.vue"), meta: { bare: true, promo: true, requiresAddress: true } },
    { path: "/offer/:campaign/waitlist", component: () => import("@/features/promo/WaitlistView.vue"), meta: { bare: true, promo: true } },
    { path: "/offer/:campaign/done", component: () => import("@/features/promo/DoneView.vue"), meta: { bare: true, promo: true } },
    // A guest opens a quote from the link in their email (spec 035)
    { path: "/quote/:name", component: () => import("@/features/quote/QuoteView.vue"), meta: { bare: true, title: "Your quote" } },
    // The same page inside the portal, for the customer the quote is addressed to (spec 050)
    { path: "/portal/quotes/:name", component: () => import("@/features/quote/QuoteView.vue"), meta: deeper("Your quote") },
    { path: "/promo/:campaign?", redirect: (to) => (to.params.campaign ? `/offer/${to.params.campaign}` : "/") },
    { path: "/start/:step(.*)", redirect: (to) => (usePromoFlow().state.campaign ? `/offer/${usePromoFlow().state.campaign}/${to.params.step}` : "/") },
    { path: "/:pathMatch(.*)*", component: () => import("@/features/shell/NotFoundView.vue"), meta: { title: "Page not found" } },
  ],
  scrollBehavior(to, from, savedPosition) {
    const withinSchedule = [to, from].every((route) => route.path.startsWith("/portal/schedule"));
    if (!withinSchedule) return { top: 0 };
    // A desktop swaps the visit beside the list, so the list stays where it was. A phone's Back returns to the same place.
    if (isWideScreen()) return false;
    return savedPosition ?? { top: 0 };
  },
});

// Promo onboarding steps need the data collected in the earlier steps.
router.beforeEach((to) => {
  const { state, reset } = usePromoFlow();
  // The address in the URL is the offer's, so every step links back under it
  if (typeof to.params.campaign === "string" && to.params.campaign !== state.campaign) {
    reset();
    state.campaign = to.params.campaign;
    state.ref = "";
  }
  // A referral link opens the offer with ?ref=<code> (spec 032); the code stays for the whole flow
  if (typeof to.query.ref === "string") state.ref = to.query.ref.slice(0, 140);
  if (to.meta.requiresAddress && !state.street) return `/offer/${to.params.campaign}/address`;
});

// An offer sign-up that has not paid sees only the Finish screen (spec 064). The server refuses its other calls as well.
router.beforeEach(async (to) => {
  if (await shouldFinishSignUp(to.path)) return FINISH_SIGN_UP_PATH;
});

// Every bare promo page takes the brand colour for the page behind it and a dark scrollbar, so no white strip shows
// where a scrollbar would be (owner, 2026-12-02). One place, not one fix per view.
router.afterEach((to) => document.documentElement.classList.toggle("promo-page", Boolean(to.meta.promo)));

export default router;
