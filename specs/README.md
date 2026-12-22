# Portal specs

One file for each feature. Open specs sit in this folder; finished ones move to [`done/`](done/). Build the open ones in the order of [the decisions of 2026-12-02](decisions-2026-12-02.md#build-list). Every spec has a Phase 0 that checks its assumptions on the real site before any code. Assume Frappe v15 only.

The goal of every spec is the one in `AGENTS.md`: a customer sees when the crew comes and what they did, manages their card, pays their invoices and keeps their details up to date, without phoning the office.

## Open

Build order, dependencies and the reasons are in [the decisions of 2026-12-02](decisions-2026-12-02.md#build-list).

| # | Spec | Screens | Needs | Status |
| :--- | :--- | :--- | :--- | :--- |
| 026 | [Offer questions as a conversation, and the recommended package](done/026-offer-conversation-and-recommendation.md) | `/offer/<slug>/questions`, `measure`, `plan` | 025 | Done 2026-12-02 |
| 027 | [Waitlist outside our zones](done/027-waitlist-outside-our-zones.md) | the offer steps, Desk report | 026 | Done 2026-12-02 |
| 028 | [Prices from a verified property](done/028-prices-from-a-verified-property.md) | Address and Quotation in Desk, **Your price** on `PropertyView` | 027 Phase 1 | Done |
| 029 | [Offer sign-up: account, subscription and the R1 card check](done/029-offer-sign-up.md) | `/offer/<slug>/details`, `done`, `CardView` | 028 | Done |
| 030 | [Maps: view a verified drawing, and a place search on every map](done/030-maps-read-only-and-place-search.md) | every map | none | Done (Phases 0 to 3) |
| 031 | [Staff setup guide](done/031-staff-setup-guide.md) | **Evergro** workspace in Desk | 027, 028 | Done |
| 032 | [Referral sign-up through the offer flow](done/032-referral-sign-up-through-the-offer.md) | `/refer/<code>` → `/offer/<slug>` | 029 | Done |
| 033 | [Member offers on the plan, and the Premium birthday month](done/033-member-offers-and-birthday-month.md) | the member popup and a card on `HomeView` | 028, 029 | Done |
| 034 | [Zones in daily use](done/034-zones-in-daily-use.md) | Route Zone map, Desk report | 030 | Done |
| 035 | [Quote link page: view, accept and pay a deposit](035-quote-link-page.md) | `/quote/<name>` | 028 | Draft |
| 036 | [Installable portal and push notifications](036-installable-portal-and-push.md) | the whole portal, **Notifications** | none | Draft |
| 037 | [One charge on the billing day](037-one-charge-on-the-billing-day.md) | `TransactionsView` | a `frappe_paystack` spec | Blocked |
| 038 | [Production go-live of the built portal work](038-production-go-live.md) | none | the owner | Blocked |
| 039 | [Google rating on our pages](039-google-rating-on-our-pages.md) | `/`, `/offer/<slug>` | Google billing (038) | Draft |
| 040 | [End-to-end walk-through and polish](040-end-to-end-walk-through-and-polish.md) | everything | 026 to 036, 039 | Draft |
| 041 | [Owner review fixes of 2026-12-03](done/041-owner-review-fixes.md) | Payments, card check, measure, offer plan, landing, Desk Subscription | 040 | Done 2026-12-03 |
| 042 | [Skip and reschedule visits](done/042-skip-and-reschedule-visits.md) | `/portal/schedule/<id>`, Service Visit in Desk | 006, 021 | Done 2026-12-03 |
| 043 | [Sign-up payment choice](043-sign-up-payment-choice.md) | Start your plan, the checkout after sign-up, yearly subscriptions | 029, 016, 032, 033 | Done 2026-12-03 (yearly consent in frappe_paystack blocked) |
| 044 | [Notifications and push](044-notifications-and-push.md) | `/portal/notifications`, the bell, the desktop panel, Push on Notification settings | 011, 036, 042 | Done 2026-12-03 (a real push checked on production only) |
| 045 | [Owner fixes of 2026-12-04](done/045-owner-fixes-2026-12-04.md) | Offer plan and add-ons, Your price, the measuring maps, Service Visit in Desk | 025, 028, 041, 042 | Done 2026-12-04 |
| 046 | [Customer defaults](done/046-customer-defaults.md) | Payment terms, price list, territory, standard terms, the quick entry's Service address, the setup guide step | 031, 041 | Done 2026-12-05 |
| 047 | [Street address autocomplete](done/047-address-autocomplete.md) | `/offer/<slug>/address` | 030 | Done 2026-12-05 |
| 048 | [Offer flow round 5](done/048-offer-flow-round-5.md) | `/offer/<slug>/*`, the new `/offer/<slug>/start` | 029, 043, 045 | Done 2026-12-05 (ask 9 moved to 049) |
| 049 | [Notifications page and events, branded member offer, full-screen mobile offer](done/049-notifications-offers-and-mobile-landing.md) | `/portal/notifications`, the desktop toasts, the member offer popup, `/offer/<slug>` and its questions on a phone | 044, 033, 048 | Done 2026-12-05 |
| 050 | [Quotation page](done/050-quotation-page.md) | `/quote/<name>`, `/portal/quotes/<name>`, Home | 035, 049 | Done 2026-12-05 |
| 051 | [Map view of Route Zones](done/051-zone-map-view.md) | `/app/route-zone/view/map`, the maps | 021, 034 | Done 2026-12-06; owner check left |
| 054 | [Zone names that never hide a property](done/054-zone-map-labels.md) | the zone maps in Desk | 051 | Done 2026-12-06; owner check left |
| 052 | [Price page, moving totals and offer progress](done/052-price-page-and-totals.md) | `/offer/<slug>/*`, quote pages, Quotation in Desk | 048, 050 | Done 2026-12-06; owner check left |
| 053 | [Amended documents show their newest version](done/053-amend-instead-of-edit.md) | checkout, notifications, quote page | 050; frappe_paystack 010 | Done 2026-12-06; owner check left |
| 062 | [Standard ERPNext Leads instead of CRM Leads](062-erpnext-lead.md) | Lead, Quotation, Waitlist report, contact form | 027, 035, 061 | In progress |
| 061 | [The customer journey: nobody has to phone us](061-customer-journey.md) | Home, quote page, waitlist, WhatsApp, pause and cancel | 027, 035, 060 | Draft |
| 070 | [One line per package](070-one-line-per-package.md) | offer pages, `/quote/<name>`, the portal plan card, Quotation, Subscription and Item Price in Desk | 028, 043, 060, 064, 065, 067 | Phases 0 to 3 merged locally 2026-12-22, not deployed; 4 to 7 wait for the owner |
| 064 | [Pay before the portal](064-pay-before-portal.md) | `/portal/finish-sign-up`, the offer's sign-up | 029, 043 | Built and merged locally 2026-12-22, not deployed (reminder and cancel are off) |
| 065 | [Pause and upgrade, no customer cancel](065-pause-and-upgrade.md) | the plan card, `/quote/<name>` | 061 | Built and merged locally 2026-12-22, not deployed |
| 066 | [One voice](066-voice.md) | every message | none | Built and merged locally 2026-12-22, not deployed |
| 067 | [Staff cancel in Desk ends the visits](067-desk-cancel-visits.md) | Subscription in Desk | 065 | Built and merged locally 2026-12-22, not deployed |
| 068 | [Branded emails, WhatsApp buttons and signatures](068-branded-messages.md) | every email and WhatsApp | 066 | Built and merged locally 2026-12-22, not deployed (new messages are off) |
| 069 | [Hold visits when overdue](069-hold-visits-when-overdue.md) | Home, Schedule, Service Visit in Desk | none | Built and merged locally 2026-12-22, not deployed (off) |
| 071 | [Save card prompt on Home](071-save-card-prompt.md) | `HomeView` | none | Built and merged locally 2026-12-22, not deployed |
| 072 | [Every visit has an owner](072-visits-have-an-owner.md) | Dispatcher role, zone windows, Visits to close | 021, 034 | Built and merged locally 2026-12-22, not deployed |
| 073 | [Payment alert on Home](073-home-payment-alert.md) | `HomeView` | 069, 071 | Built and merged locally 2026-12-22, not deployed |

## Done

All in [`done/`](done/). A done spec whose follow-up work moved says where in its status line.

| # | Spec | Mockup screens | Needs | Status |
| :--- | :--- | :--- | :--- | :--- |
| 001 | [Login, landing and root routing](done/001-login-landing-and-root-routing.md) | `/`, `/login` | none | Done |
| 002 | [Frontend foundation and config](done/002-frontend-foundation-and-config.md) | whole app | 001 | Done |
| 003 | [Customer API and security](done/003-customer-api-and-security.md) | whole app | 002 | Done |
| 004 | [App shell and navigation](done/004-app-shell-and-navigation.md) | shell, header, tabs | 003 | Done |
| 006 | [Schedule and service visits](done/006-schedule-and-service-visits.md) | `ScheduleView`, `VisitDetailView` | 003 | Done |
| 005 | [Home](done/005-home.md) | `HomeView` | 003, 006 (Phase 4: 008, 011) | Done |
| 007 | [Account profile and password](done/007-account-profile-and-password.md) | `AccountView`, `ProfileView`, `PasswordView` | 003 | Done |
| 008 | [Properties](done/008-properties.md) | `PropertiesView`, `PropertyView` | 003 | Done |
| 009 | [Payments](done/009-payments.md) | `PaymentsView`, `TransactionsView`, `CardView`, `CheckoutView` | 003, `frappe_paystack` | Done |
| 010 | [Referrals](done/010-referrals.md) | `ReferView`, `/refer/<code>` | 003 | Done. Phase 6 is 032 |
| 011 | [Notification settings](done/011-notification-settings.md) | `NotificationsView`, `ChannelView` | 003 | Done |
| 012 | [Support](done/012-support.md) | `SupportView` | 003 | Done |
| 013 | [Promo onboarding](done/013-promo-onboarding.md) | `/offer/<slug>/*` | all above, 025 | Closed 2026-12-02: built as 025, sign-up moved to 029 |
| 014 | [Keep the app name](done/014-rename-app.md) | none | none | Done. Not renamed |
| 015 | [Photos stay in step](done/015-photo-sync.md) | none (Desk) | 003 | Done |
| 016 | [Billing day](done/016-billing-day.md) | **Billing date** card on `PaymentsView` | 009, `frappe_paystack` spec 005 | Done. Phase 5 is 037 |
| 017 | [Portal rollout](done/017-portal-rollout.md) | none (Desk) | 003, 006, 009 | Done |
| 018 | [Senders obey notification settings](done/018-senders-obey-notification-settings.md) | none | 011, `frappe_paystack` | Done |
| 019 | [Area pricing and the property pin](done/019-area-pricing-and-property-pin.md) | **Lawn and paving** card on `PropertyView`, the measuring screen | 008 | Done (phases 1 to 6) |
| 020 | [Quote follow-up](done/020-quote-follow-up.md) | none (Desk) | none | Done |
| 021 | [Route zones and visits from subscriptions](done/021-route-zones-and-visits.md) | none (Desk); visits show on `ScheduleView` | 006, 019 | Done (Phase 1). Follow-up is 034 |
| 022 | [Record naming](done/022-record-naming.md) | none (Desk) | none | Done (Phase 1, dev). Production renames not planned (038) |
| 023 | [Property front image](done/023-property-front-image.md) | the photo on `PropertiesView` and `PropertyView` | 008, 019 | Done (Phase 1); Google billing in 038 |
| 024 | [Campaign offers and campaign emails](done/024-campaign-offers.md) | `/offer/<slug>` | 012 | Done (Phase 1) |
| 025 | [Offer packages, questions and sliced pricing](done/025-offer-packages-and-questions.md) | `/offer/<slug>/*`, Home guide | 013, 019, 021, 024 | Done. Follow-up in 026, 027, 029, 033 |

Spec 006 comes before 005 because Home reads visits.

[`data-model.md`](data-model.md) lists every doctype, custom field and setting the specs create. Read it before you build anything that stores data.

## How to use a spec

1. Read the whole spec. Run **Phase 0** first. It records what is really on the site.
2. Do one phase. Run its automated checks and its hand checks. Commit. Stop.
3. Tick the phase in **Progress** and note anything that differed from the plan.

## Test tools

| Level | Tool | Where |
| :--- | :--- | :--- |
| Backend | `bench run-tests` (Frappe test case) | `portal/tests/` |
| Frontend unit | Vitest. Add it in spec 002 | `frontend/src/**/*.test.ts` |
| Flows | Playwright against `evergro.local` | `frontend/e2e/` |

## Decided on 2026-11-27

| Question | Answer |
| :--- | :--- |
| Scope | The four-tab mockup specs. Quotations on Home, support tickets, FAQs, Home alerts and the active plan and billing day screen from the old MVP plan are out of scope for now. Each needs its own spec later |
| Promo onboarding | The portal owns it (spec 013). It is a nice to have and is built last. It replaces `/promo/summer-special` in `frappe_paystack` |
| UI stack | Tailwind 3 with `frappe-ui` for data and, where it fits, components (spec 002) |
| Landing page | Stays at `/` for everyone and never redirects. `/home` is not used (spec 001) |
| Pay now | Any unpaid invoice (spec 009) |
| R1 card check | Kept and credited on the next invoice (spec 009) |
| Customer name | Read only in the portal (spec 007) |
| Visits | New `Service Visit` doctype, not `Maintenance Visit`. Budgeted hours come from price per visit and a target rate, split across the crew (spec 006) |
| Support numbers | From the default `Company`: `phone_no` and a new `custom_whatsapp` field (spec 012) |
| Promo payment | R1 at checkout to save the card. The rest is due on the day of service and collected with the saved card. Subscriptions start on the next billing date, and staff invoice the first cycle by hand (spec 013). Refined 2026-12-02 (spec 029): the first visit day becomes the billing day, so there is no part cycle to invoice by hand |
| Lawn map | Google Maps JavaScript API with the site's `google_maps_api_key` (spec 013) |
| App name | Stays `portal`, repo `evergro-portal` (spec 014) |

## Open questions across all specs

1. Where is consent for contact recorded for a promo lead (spec 013, POPIA)? Answered 2026-12-02: a CRM Note on the lead with the date and the exact wording, and for terms a note per acceptance with the version (spec 025 Decision 24); a signed-up customer also gets a Comment (spec 029 Decision 11).
2. Should visits be generated from each Subscription automatically (spec 006)? Answered 2026-12-01: yes, when staff tick **Create service visits** on it (spec 021).
3. Can one login have two customers (spec 003)? Answered: yes, through the customer's `portal_users` rows, with a switch in the portal (`docs/guides/switch-customer.md`).
