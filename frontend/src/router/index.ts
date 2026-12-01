import { createRouter, createWebHistory } from "vue-router";
import { DEFAULT_CAMPAIGN, usePromoFlow } from "@/features/promo/usePromoFlow";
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
    { path: "/portal/support", component: () => import("@/features/support/SupportView.vue") },
    { path: "/portal/account", component: () => import("@/features/account/AccountView.vue") },
    { path: "/portal/account/profile", component: () => import("@/features/account/profile/ProfileView.vue"), meta: deeper("Your Profile") },
    { path: "/portal/account/password", component: () => import("@/features/account/profile/PasswordView.vue"), meta: deeper("Change Password") },
    { path: "/portal/account/payments", component: () => import("@/features/account/payments/PaymentsView.vue"), meta: deeper("Your Payments") },
    { path: "/portal/account/payments/transactions", component: () => import("@/features/account/payments/TransactionsView.vue"), meta: deeper("Transactions") },
    { path: "/portal/account/payments/card", component: () => import("@/features/account/payments/CardView.vue"), meta: deeper("Active Card") },
    { path: "/portal/account/payments/checkout", component: () => import("@/features/account/payments/CheckoutView.vue"), meta: deeper("Secure Payment") },
    { path: "/portal/account/refer", component: () => import("@/features/account/ReferView.vue"), meta: deeper("Refer a Friend") },
    { path: "/portal/account/properties", component: () => import("@/features/account/properties/PropertiesView.vue"), meta: deeper("My Properties") },
    { path: "/portal/account/properties/:id", component: () => import("@/features/account/properties/PropertyView.vue"), meta: deeper("Property Details") },
    { path: "/portal/account/properties/:id/measure", component: () => import("@/features/account/properties/measure/MeasureView.vue"), meta: { bare: true, title: "Measure your lawn" } },
    { path: "/portal/account/notifications", component: () => import("@/features/account/notifications/NotificationsView.vue"), meta: deeper("Notification Settings") },
    { path: "/portal/account/notifications/email", component: () => import("@/features/account/notifications/ChannelView.vue"), props: { channel: "Email" }, meta: deeper("Email Notifications") },
    { path: "/portal/account/notifications/whatsapp", component: () => import("@/features/account/notifications/ChannelView.vue"), props: { channel: "WhatsApp" }, meta: deeper("WhatsApp Notifications") },
    // Offers and promotions live only under /offer (owner, 2026-12-01). The old /promo and /start addresses redirect here.
    { path: "/offer/:campaign", component: () => import("@/features/offer/OfferView.vue"), meta: { bare: true } },
    { path: "/offer/:campaign/address", component: () => import("@/features/promo/PromoLandingView.vue"), meta: { bare: true } },
    { path: "/offer/:campaign/locate", component: () => import("@/features/promo/LocateView.vue"), meta: { bare: true, requiresAddress: true } },
    { path: "/offer/:campaign/details", component: () => import("@/features/promo/DetailsView.vue"), meta: { bare: true, requiresAddress: true } },
    { path: "/offer/:campaign/pricing", redirect: (to) => `/offer/${to.params.campaign}/guide` },
    { path: "/offer/:campaign/guide", component: () => import("@/features/promo/GuideView.vue"), meta: { bare: true, requiresAddress: true, requiresLayout: true } },
    { path: "/offer/:campaign/plan", component: () => import("@/features/promo/PlanView.vue"), meta: { bare: true, requiresAddress: true, requiresLayout: true } },
    { path: "/offer/:campaign/success", component: () => import("@/features/promo/PromoSuccessView.vue"), meta: { bare: true } },
    { path: "/offer/:campaign/checkout", component: () => import("@/features/promo/PromoCheckoutView.vue"), meta: { bare: true, requiresAddress: true, requiresLayout: true } },
    { path: "/offer/:campaign/analysing", component: () => import("@/features/promo/AnalysingView.vue"), meta: { bare: true, requiresAddress: true, requiresLayout: true } },
    { path: "/offer/:campaign/quote-requested", component: () => import("@/features/promo/QuoteRequestedView.vue"), meta: { bare: true, requiresAddress: true } },
    { path: "/offer/:campaign/waitlist", component: () => import("@/features/promo/WaitlistView.vue"), meta: { bare: true, requiresAddress: true } },
    { path: "/promo/:campaign?", redirect: (to) => `/offer/${to.params.campaign || DEFAULT_CAMPAIGN}` },
    { path: "/start/:step(.*)", redirect: (to) => `/offer/${usePromoFlow().state.campaign || DEFAULT_CAMPAIGN}/${to.params.step}` },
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
  const { state } = usePromoFlow();
  if (to.meta.requiresAddress && !state.address) return `/offer/${to.params.campaign}/address`;
  if (to.meta.requiresLayout && !state.layoutId) return `/offer/${to.params.campaign}/details`;
});

export default router;
