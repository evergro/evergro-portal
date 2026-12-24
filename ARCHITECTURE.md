# Architecture

How the Evergro Portal is built. Each section says what exists **today** and what a spec **plans**. When this file and the code disagree, the code is right: fix this file in the same commit.

## Overview

The portal is a Frappe app that gives Evergro customers one place to see their visits, pay and manage their account. A public Jinja landing page sits at `/`, the standard Frappe login at `/login` is restyled, and a Vue 3 single-page app is served at `/portal`. The Vue app reads data only through whitelisted methods in `portal.api.portal`, which work out the customer from the session and return the shapes in `frontend/src/types/index.ts`.

## Boundaries

| Question | Answer |
| :--- | :--- |
| Can it be installed alone? | No. It needs ERPNext and `frappe_paystack` |
| Needs | Frappe, ERPNext, `frappe_paystack` (cards and payment pages) |
| Frappe versions | v15 only for now |
| Touches Desk (`/app`) | No. Staff keep using Desk as it is |
| Used by | `evergro_team` writes the arrival and finish times and crew hours of the `Service Visit` records the portal shows |

## How a request flows

```text
Browser
  │
  ├── /                 → portal/www/index.html + index.py      (Jinja, public)
  ├── /login            → portal/www/login.html + login.py      (Jinja, public)
  ├── /portal, /portal/* → portal/www/portal/index.html + index.py
  │                        loads the built Vue app from /assets/portal/portal/
  │                        │
  │                        └── Vue router picks the screen
  │                             └── composable in src/data/ (createResource)
  │                                  └── /api/method/portal.api.portal.<method>
  │                                       └── portal/services/<topic>.py
  │                                            └── ERPNext doctypes
  └── /app              → Frappe Desk (staff only)
```

**Today:** `role_home_page` in `hooks.py` sends a logged-in customer who opens `/` to the portal. **Planned (spec 001):** `/` renders the landing page for everyone, and one function, `get_dashboard_url(user)`, decides where **View dashboard** and the login go.

## Frontend

| Layer | Where | What it does |
| :--- | :--- | :--- |
| Entry | `frontend/src/main.ts` | Mounts the app and the router |
| Routes | `frontend/src/router/index.ts` | Every screen has a real URL under `/portal`, `/promo` or `/start` |
| Shell | `frontend/src/layouts/AppShell.vue` | Side nav on wide screens, bottom tab bar on phones. Tabs and the active tab come from `config/navigation.ts`. The person and their customer are shown once, in `AccountMenu.vue` (bottom of the side nav, or the avatar on phones), which also switches customer and logs out |
| Screens | `frontend/src/features/<area>/` | One responsive component per screen |
| Shared UI | `frontend/src/components/` | Cards, buttons, rows, badges from the mockup |
| Contract | `frontend/src/types/index.ts` | The shape every API method returns |
| Data | `frontend/src/data/` | One composable per kind of data, built on `createResource` (`useProfile`, `useCustomers`, `useVisits`) |
| Mock data | `frontend/src/services/mockApi.ts`, `promoApi.ts` | Fake data the mockup uses. Removed screen by screen |

Styling is Tailwind 3 with the `frappe-ui` preset (`tailwind.config.js`). Brand tokens are CSS variables in `frontend/src/index.css` (`--color-primary`, `--color-accent` and their soft versions). The landing and login pages have their own copy of the same colours. Both move to `evergro_core` when that app exists. `tailwind.config.js` turns each variable into a Tailwind colour through `color-mix`, so opacity classes like `border-primary/12` work, and adds the in-between opacity steps the screens use (6, 7, 8, 12, 35, 45, 55, 65). With a bare `var()` Tailwind drops those classes without a word; `src/brandOpacity.test.ts` fails if a screen uses one that is not built. frappe-ui components are themed by pointing their colour variables (`--surface-gray-9` and so on) at the brand variables, scoped to one component: the date picker's calendar, in `index.css`.

**Today:** `main.ts` sets up `frappe-ui` (`setConfig`, the `frappe-ui/vite` plugin, the CSRF token in the boot data) and the profile, the customer list, Schedule, Home, Your Profile and Change Password come from `portal.api.portal`. Schedule (`features/schedule/`) is one page for both sizes: a switch shows the list (with filters, loading older visits as it scrolls) or the calendar. From 1024 px that is the left column and the visit is the right one, each scrolling on its own; below it `/portal/schedule/<id>` opens the visit full screen. Every other screen still reads `mockApi.ts`, `promoApi.ts` through `services/api.ts`, and moves to a composable in `src/data/` as its spec lands. `VITE_USE_MOCK_API` switches the migrated ones back to the mocks.

## Backend

| Part | Where | What it does |
| :--- | :--- | :--- |
| Hooks | `portal/hooks.py` | Home page, route rules, fixtures, `Service Visit` permission hooks, the shared-doctype check after install and migrate |
| Pages | `portal/www/` | Landing, login and the host page for the Vue app |
| API | `portal/api/portal.py` | Thin whitelisted methods for logged-in customers |
| Rollout API | `portal/api/rollout.py` | Staff only (System Manager): `invite_customers` and `get_rollout_status`. `services/rollout.py` works out each customer's status and sends the invites, one savepoint per customer (spec 017) |
| Guest API | `portal/api/promo.py` (planned, spec 013) | Rate-limited methods for the promo flow |
| Services | `portal/services/<topic>.py` | The logic behind each method, one file per topic. `visits.py` lists and reads visits, `visit_budget.py` (`VisitBudget`) works out budgeted and actual man-hours for the `Service Visit` controller, `billing_day.py` holds the customer's payment date: the next billing date (31 means the last day of the month), the limits on changing it, and the `Sales Invoice` `before_validate` hook that sets the due date of a new subscription invoice (spec 016). `support.py` reads the office phone and WhatsApp numbers of the default company for `get_support` and the guest method `get_public_support` in `portal/api/promo.py` (spec 012) |
| Overrides | `portal/overrides/subscription.py` | Fixes **Cancel Subscription** on ERPNext v15 (it compared a text date with a date). Remove the date fix when ERPNext fixes it. The Desk Cancel button asks whether to skip all upcoming visits now; the visits after the paid month are always skipped (`services/plan_end.py`, spec 067) |
| Permissions | `portal/permissions.py` | A customer reads only their own `Service Visit` records, and so only their own visit photos |
| Fixtures | `portal/fixtures/custom_field.json` | Custom fields on standard doctypes |

## DocTypes

### Owned by this app

**Today:** `Service Visit`, `Service Visit Task` and `Service Visit Crew Member` (006, shared, see below), in `portal/evergro/doctype/`. `Customer Notification Setting` (011). **Planned:** `Customer Referral` and `Evergro Portal Settings` (010), and `Promo Campaign`, `Service Area`, `Service Bundle`, `Service Bundle Include`, `Service Bundle Price` and `Promo Plan` (013). Fields and reasons are in [`specs/data-model.md`](specs/data-model.md).

### Shared with other apps

A shared doctype is used by more than one Evergro app. Each app creates it only if it does not exist yet, then uses it as its own. If it exists without a field this app needs, the install stops with an error that names the missing fields.

| DocType | Created by | Also used by |
| :--- | :--- | :--- |
| `Service Visit`, `Service Visit Task`, `Service Visit Crew Member` (006) | `portal` (installed first). `evergro_team` must use them, not define its own | `evergro_team` writes visit times and crew hours, the portal reads them. `portal/install.py` checks the fields the portal reads after install and migrate |

### Edits to standard doctypes

| DocType | Field | Why | Status |
| :--- | :--- | :--- | :--- |
| `Company` | `custom_whatsapp` | Support WhatsApp number, next to the standard `phone_no` | Planned, 012 |
| `Paystack Customer Authorization` | `custom_default` | Marks the one active card | Today |
| `Customer` | `custom_referral_code` | The code a customer shares | Planned, 010 |
| `Address` | `custom_photo`, `custom_access_notes` | Property photo and gate notes | Planned, 008 |
| `Subscription` | `custom_service_address` | Ties a plan to one property | Planned, 008 |
| `Subscription Plan` | `custom_visits_per_month` | Frequency and price per visit, and the visit budget | Today, 006 |
| `Item` | `custom_target_hourly_rate` | Target revenue for each man-hour on a service | Today, 006 |
| `Company` | `custom_default_target_hourly_rate` | The default target when a service has none | Today, 006 |

## Hooks, routes and API

### Routes

| Route | Served by | Today | Planned |
| :--- | :--- | :--- | :--- |
| `/` | `www/index.py` | Landing for guests only | Landing for everyone (001) |
| `/login` | `www/login.py` | Logged-in users go to `/` | Logged-in users go to their dashboard (001) |
| `/portal/<path>` | `www/portal/index.py` via `website_route_rules` | Login required | Same |
| `/promo/<path>`, `/start/<path>` | the same page | Not sent to the Vue app, so a refresh fails (`/promo/summer-special` is a `frappe_paystack` page) | Route rules, no login (002, 004) |

### Whitelisted methods (`portal.api.portal`)

**Today:** `get_customers`, `switch_customer`, `get_profile`, `get_schedule_options`, `get_visits`, `get_visit`, `update_profile`, `get_private_image`, `get_addresses`, `get_invoices`, `get_payment_methods`, `set_default_payment_method`, `remove_payment_method`. They find the customer from the session through the Customer's **Portal Users** rows (`portal/services/customer.py`) and check ownership of every id. The full method map is in spec 003. The two card methods that break the one-card rule are removed in spec 009.

### Scheduled jobs and doc events

`on_update` of `User`, `Contact`, `Customer` and `Lead` runs `portal.services.photo_sync.sync_photo`: a new photo fills the linked records that have none (spec 015). No scheduled jobs.

## Security

- The customer comes from the session. No method takes a customer argument.
- Every record id from the client is checked against that customer, and a record that is not theirs answers "not found".
- Customers are `Website User` accounts, so Frappe refuses them at `/app`.
- The Google Maps browser key comes from the site config `google_maps_api_key`, never from the repo. It is restricted to the site's domains in Google Cloud.
- Google bills each map and lookup (spec 051). A page makes one `google.maps.Map` and screens borrow it (`services/measure/sharedMap.ts`), nothing loads until a map's box is on screen, and found places are kept in `localStorage` for 30 days (`placeCache.ts`).
- The Map view of Route Zone is ours: `route_zone_list.js` replaces `setup_view` and `refresh` of `frappe.views.MapView` for that doctype only. A Frappe upgrade that changes those two needs a check.
- The card `authorization_code` is a Password field. It is read only inside the server with `get_password` and never returned or logged.

## File tree

Generated by `python3 scripts/generate_tree.py --write`. Do not edit by hand.

<!-- tree:start -->
```text
070-phases-4-7/
├── docs/
│   ├── development/
│   │   ├── first-contribution.md
│   │   ├── run-locally.md
│   │   └── test-users.md
│   ├── guides/
│   │   ├── add-a-service-visit.md
│   │   ├── add-before-and-after-photos.md
│   │   ├── add-evergro-to-your-phone.md
│   │   ├── cap-google-maps-spending.md
│   │   ├── change-your-password.md
│   │   ├── choose-your-notifications.md
│   │   ├── choose-your-payment-date.md
│   │   ├── close-the-days-visits.md
│   │   ├── find-your-way-around.md
│   │   ├── follow-up-open-quotes.md
│   │   ├── get-help.md
│   │   ├── hand-prices.md
│   │   ├── hold-visits-when-overdue.md
│   │   ├── how-the-website-is-put-together.md
│   │   ├── invite-customers-to-the-portal.md
│   │   ├── launch-checklist-cloudflare-and-search-console.md
│   │   ├── link-a-login-to-a-customer.md
│   │   ├── log-in-and-out.md
│   │   ├── messages-catalogue.md
│   │   ├── move-old-plans.md
│   │   ├── pause-or-upgrade-your-plan.md
│   │   ├── pay-an-invoice.md
│   │   ├── price-packages-and-offer-questions.md
│   │   ├── quote-from-a-verified-property.md
│   │   ├── raise-prices.md
│   │   ├── re-zone-customers.md
│   │   ├── read-the-evergro-dashboard.md
│   │   ├── refer-a-friend.md
│   │   ├── run-a-campaign-offer.md
│   │   ├── see-and-download-your-invoices.md
│   │   ├── see-the-waitlist.md
│   │   ├── see-the-zone-map.md
│   │   ├── see-whats-next-on-home.md
│   │   ├── see-your-notifications.md
│   │   ├── see-your-properties.md
│   │   ├── see-your-visits.md
│   │   ├── send-a-quote-link.md
│   │   ├── set-up-a-new-site.md
│   │   ├── set-up-a-property.md
│   │   ├── set-up-route-zones.md
│   │   ├── sign-up-from-an-offer.md
│   │   ├── site-map.md
│   │   ├── switch-customer.md
│   │   ├── update-your-card.md
│   │   ├── update-your-profile.md
│   │   ├── whatsapp-templates.md
│   │   ├── where-to-find-it.md
│   │   └── write-a-blog-post.md
│   ├── images/
│   │   └── guides/
│   │       ├── account-laptop-light.webp
│   │       ├── account-menu-laptop-light.webp
│   │       ├── account-menu-phone-light.webp
│   │       ├── account-phone-light.webp
│   │       ├── address-make-quotation-desk-light.webp
│   │       ├── address-measure-desk-light.webp
│   │       ├── address-property-desk-light.webp
│   │       ├── address-verified-map-desk-light.webp
│   │       ├── area-open-preview-desk-light.webp
│   │       ├── area-pricing-settings-desk-light.webp
│   │       ├── billing-date-phone-light.webp
│   │       ├── billing-date-picker-phone-light.webp
│   │       ├── campaign-email-phone-light.webp
│   │       ├── card-check-notice-phone-light.webp
│   │       ├── card-check-phone-light.webp
│   │       ├── card-phone-light.webp
│   │       ├── card-updated-phone-light.webp
│   │       ├── checkout-details-phone-light.webp
│   │       ├── checkout-laptop-light.webp
│   │       ├── checkout-late-fee-laptop-dark.webp
│   │       ├── checkout-late-fee-laptop-light.webp
│   │       ├── checkout-late-fee-phone-dark.webp
│   │       ├── checkout-late-fee-phone-light.webp
│   │       ├── checkout-new-card-phone-light.webp
│   │       ├── checkout-paid-phone-light.webp
│   │       ├── checkout-phone-light.webp
│   │       ├── checkout-subscription-phone-light.webp
│   │       ├── customer-portal-users-desk-light.webp
│   │       ├── evergro-setup-guide-desk-dark.webp
│   │       ├── evergro-setup-guide-desk-light.webp
│   │       ├── evergro-workspace-phone-dark.webp
│   │       ├── evergro-workspace-phone-light.webp
│   │       ├── home-birthday-phone-light.webp
│   │       ├── home-checklist-phone-light.webp
│   │       ├── home-laptop-light.webp
│   │       ├── home-last-visit-phone-light.webp
│   │       ├── home-member-offer-day-phone-light.webp
│   │       ├── home-member-offer-phone-light.webp
│   │       ├── home-nothing-booked-phone-light.webp
│   │       ├── home-on-hold-phone-light.webp
│   │       ├── home-phone-light.webp
│   │       ├── home-save-card-phone-light.webp
│   │       ├── home-visits-laptop-light.webp
│   │       ├── home-visits-phone-light.webp
│   │       ├── install-android-light.webp
│   │       ├── install-iphone-light.webp
│   │       ├── item-before-after-desk-light.webp
│   │       ├── lawn-area-band-desk-light.webp
│   │       ├── lawn-area-band-list-desk-light.webp
│   │       ├── log-out-confirm-laptop-light.webp
│   │       ├── login-laptop-light.webp
│   │       ├── login-link-phone-light.webp
│   │       ├── login-link-sent-laptop-light.webp
│   │       ├── login-phone-light.webp
│   │       ├── measure-laptop-light.webp
│   │       ├── measure-phone-light.webp
│   │       ├── measure-verified-phone-light.webp
│   │       ├── not-found-phone-light.webp
│   │       ├── not-linked-phone-light.webp
│   │       ├── notification-list-phone-light.webp
│   │       ├── notification-page-laptop-light.webp
│   │       ├── notification-toast-laptop-light.webp
│   │       ├── notifications-email-phone-light.webp
│   │       ├── notifications-phone-light.webp
│   │       ├── offer-address-desktop-dark.webp
│   │       ├── offer-address-desktop-light.webp
│   │       ├── offer-address-phone-dark.webp
│   │       ├── offer-address-phone-light.webp
│   │       ├── offer-details-phone-dark.webp
│   │       ├── offer-details-phone-light.webp
│   │       ├── offer-hero-laptop-dark.webp
│   │       ├── offer-hero-laptop-light.webp
│   │       ├── offer-hero-phone-dark.webp
│   │       ├── offer-hero-phone-light.webp
│   │       ├── offer-hero-phone-small-dark.webp
│   │       ├── offer-hero-phone-small-light.webp
│   │       ├── offer-hero-tablet-dark.webp
│   │       ├── offer-hero-tablet-light.webp
│   │       ├── offer-landing-laptop-dark.webp
│   │       ├── offer-landing-laptop-light.webp
│   │       ├── offer-landing-phone-dark.webp
│   │       ├── offer-landing-phone-light.webp
│   │       ├── offer-landing-phone-small-dark.webp
│   │       ├── offer-landing-phone-small-light.webp
│   │       ├── offer-landing-tablet-dark.webp
│   │       ├── offer-landing-tablet-light.webp
│   │       ├── offer-laptop-light.webp
│   │       ├── offer-members-laptop-dark.webp
│   │       ├── offer-members-laptop-light.webp
│   │       ├── offer-members-phone-dark.webp
│   │       ├── offer-members-phone-light.webp
│   │       ├── offer-members-phone-small-dark.webp
│   │       ├── offer-members-phone-small-light.webp
│   │       ├── offer-members-tablet-dark.webp
│   │       ├── offer-members-tablet-light.webp
│   │       ├── offer-plan-biweekly-laptop-dark.webp
│   │       ├── offer-plan-biweekly-laptop-light.webp
│   │       ├── offer-plan-biweekly-phone-dark.webp
│   │       ├── offer-plan-biweekly-phone-light.webp
│   │       ├── offer-plan-premium-laptop-dark.webp
│   │       ├── offer-plan-premium-laptop-light.webp
│   │       ├── offer-plan-premium-phone-dark.webp
│   │       ├── offer-plan-premium-phone-light.webp
│   │       ├── offer-plan-recommended-laptop-dark.webp
│   │       ├── offer-plan-recommended-laptop-light.webp
│   │       ├── offer-plan-recommended-phone-dark.webp
│   │       ├── offer-plan-recommended-phone-light.webp
│   │       ├── offer-plan-standard-laptop-dark.webp
│   │       ├── offer-plan-standard-laptop-light.webp
│   │       ├── offer-plan-standard-phone-dark.webp
│   │       ├── offer-plan-standard-phone-light.webp
│   │       ├── offer-question-desktop-dark.webp
│   │       ├── offer-question-desktop-light.webp
│   │       ├── offer-question-phone-dark.webp
│   │       ├── offer-question-phone-light.webp
│   │       ├── offer-rating-phone-light.webp
│   │       ├── offer-resume-plan-phone-light.webp
│   │       ├── offer-standard-laptop-dark.webp
│   │       ├── offer-standard-laptop-light.webp
│   │       ├── offer-standard-phone-dark.webp
│   │       ├── offer-standard-phone-light.webp
│   │       ├── offer-standard-phone-small-dark.webp
│   │       ├── offer-standard-phone-small-light.webp
│   │       ├── offer-standard-tablet-dark.webp
│   │       ├── offer-standard-tablet-light.webp
│   │       ├── offer-start-phone-dark.webp
│   │       ├── offer-start-phone-light.webp
│   │       ├── offer-success-phone-dark.webp
│   │       ├── offer-success-phone-light.webp
│   │       ├── offer-waitlist-phone-dark.webp
│   │       ├── offer-waitlist-phone-light.webp
│   │       ├── offer-working-out-phone-dark.webp
│   │       ├── offer-working-out-phone-light.webp
│   │       ├── package-prices-desk-dark.webp
│   │       ├── package-prices-desk-light.webp
│   │       ├── password-phone-light.webp
│   │       ├── plan-laptop-light.webp
│   │       ├── plan-pause-confirm-laptop-light.webp
│   │       ├── plan-pause-confirm-phone-light.webp
│   │       ├── plan-pause-laptop-light.webp
│   │       ├── plan-pause-phone-light.webp
│   │       ├── plan-paused-laptop-light.webp
│   │       ├── plan-paused-phone-light.webp
│   │       ├── plan-phone-light.webp
│   │       ├── plan-upgrade-quote-phone-light.webp
│   │       ├── portal-rollout-report-light.webp
│   │       ├── portal-settings-desk-light.webp
│   │       ├── price-increase-customers-desk-dark.webp
│   │       ├── price-increase-customers-desk-light.webp
│   │       ├── price-increase-desk-dark.webp
│   │       ├── price-increase-desk-light.webp
│   │       ├── profile-birthday-phone-light.webp
│   │       ├── profile-laptop-light.webp
│   │       ├── profile-phone-error-light.webp
│   │       ├── profile-phone-light.webp
│   │       ├── properties-by-zone-desk-light.webp
│   │       ├── properties-laptop-light.webp
│   │       ├── properties-phone-light.webp
│   │       ├── property-laptop-light.webp
│   │       ├── property-notes-phone-light.webp
│   │       ├── property-phone-light.webp
│   │       ├── property-price-phone-light.webp
│   │       ├── property-start-plan-phone-light.webp
│   │       ├── quotation-start-subscription-desk-light.webp
│   │       ├── quote-accept-phone-light.webp
│   │       ├── quote-before-after-laptop-light.webp
│   │       ├── quote-before-after-phone-light.webp
│   │       ├── quote-copy-link-desk-light.webp
│   │       ├── quote-decline-phone-light.webp
│   │       ├── quote-follow-up-notifications-desk-light.webp
│   │       ├── quote-follow-up-todo-desk-light.webp
│   │       ├── quote-home-card-phone-light.webp
│   │       ├── quote-lapsed-phone-light.webp
│   │       ├── quote-link-phone-light.webp
│   │       ├── quote-pdf-light.webp
│   │       ├── quote-plan-choice-laptop-light.webp
│   │       ├── quote-plan-choice-phone-light.webp
│   │       ├── quote-portal-laptop-light.webp
│   │       ├── quote-summary-plan-laptop-light.webp
│   │       ├── quote-summary-plan-phone-light.webp
│   │       ├── refer-laptop-light.webp
│   │       ├── refer-offer-clean-up-phone-dark.webp
│   │       ├── refer-offer-clean-up-phone-light.webp
│   │       ├── refer-offer-phone-dark.webp
│   │       ├── refer-offer-phone-light.webp
│   │       ├── refer-phone-light.webp
│   │       ├── refer-share-fallback-laptop-light.webp
│   │       ├── reschedule-request-desk-light.webp
│   │       ├── route-zone-desk-light.webp
│   │       ├── route-zone-search-desk-light.webp
│   │       ├── schedule-calendar-phone-light.webp
│   │       ├── schedule-confirming-phone-light.webp
│   │       ├── schedule-history-laptop-light.webp
│   │       ├── schedule-laptop-light.webp
│   │       ├── schedule-list-phone-light.webp
│   │       ├── schedule-on-hold-phone-light.webp
│   │       ├── schedule-visit-laptop-light.webp
│   │       ├── service-visit-desk-light.webp
│   │       ├── service-visit-rescheduled-desk-light.webp
│   │       ├── site-map-laptop-light.webp
│   │       ├── site-map-phone-light.webp
│   │       ├── subscription-create-visits-desk-light.webp
│   │       ├── subscription-discount-desk-dark.webp
│   │       ├── subscription-discount-desk-light.webp
│   │       ├── subscription-service-address-desk-light.webp
│   │       ├── support-phone-light.webp
│   │       ├── switch-customer-menu-laptop-light.webp
│   │       ├── switch-customer-phone-light.webp
│   │       ├── transactions-laptop-light.webp
│   │       ├── transactions-phone-light.webp
│   │       ├── visit-change-laptop-light.webp
│   │       ├── visit-declined-phone-light.webp
│   │       ├── visit-move-dialog-phone-light.webp
│   │       ├── visit-phone-light.webp
│   │       ├── visit-skip-phone-light.webp
│   │       ├── visit-waiting-phone-light.webp
│   │       ├── visits-to-close-desk-dark.webp
│   │       ├── visits-to-close-desk-light.webp
│   │       ├── waitlist-by-area-report-light.webp
│   │       ├── website-blog-list-light.webp
│   │       ├── website-blog-post-light.webp
│   │       ├── website-contact-light.webp
│   │       ├── website-contact-phone-light.webp
│   │       ├── website-home-phone-light.webp
│   │       ├── website-privacy-light.webp
│   │       ├── website-projects-light.webp
│   │       ├── website-terms-light.webp
│   │       ├── zone-map-card-desk-dark.webp
│   │       ├── zone-map-card-desk-light.webp
│   │       ├── zone-map-desk-dark.webp
│   │       ├── zone-map-desk-light.webp
│   │       ├── zone-map-names-desk-dark.webp
│   │       └── zone-map-names-desk-light.webp
│   ├── introduction/
│   │   ├── how-it-works.md
│   │   └── what-is-the-portal.md
│   ├── reference/
│   │   ├── api.md
│   │   └── doctypes.md
│   └── index.md
├── frontend/
│   ├── .vscode/
│   │   └── extensions.json
│   ├── e2e/
│   │   ├── access.spec.ts
│   │   ├── address-verified-map.spec.ts
│   │   ├── amended-checkout.spec.ts
│   │   ├── billing-day.spec.ts
│   │   ├── birthday-month.spec.ts
│   │   ├── customers.spec.ts
│   │   ├── dialog-no-shift.spec.ts
│   │   ├── docs-screenshots-amended-checkout.spec.ts
│   │   ├── docs-screenshots-home.spec.ts
│   │   ├── docs-screenshots-journey.spec.ts
│   │   ├── docs-screenshots-measure.spec.ts
│   │   ├── docs-screenshots-member-offer.spec.ts
│   │   ├── docs-screenshots-notification-list.spec.ts
│   │   ├── docs-screenshots-notifications.spec.ts
│   │   ├── docs-screenshots-offer-landing.spec.ts
│   │   ├── docs-screenshots-offer.spec.ts
│   │   ├── docs-screenshots-owner-review.spec.ts
│   │   ├── docs-screenshots-payments.spec.ts
│   │   ├── docs-screenshots-plan.spec.ts
│   │   ├── docs-screenshots-profile.spec.ts
│   │   ├── docs-screenshots-properties.spec.ts
│   │   ├── docs-screenshots-quote-before-after.spec.ts
│   │   ├── docs-screenshots-quote-plan-choice.spec.ts
│   │   ├── docs-screenshots-quote.spec.ts
│   │   ├── docs-screenshots-refer.spec.ts
│   │   ├── docs-screenshots-schedule.spec.ts
│   │   ├── docs-screenshots-support.spec.ts
│   │   ├── docs-screenshots-visit-changes.spec.ts
│   │   ├── docs-screenshots-zone-map.spec.ts
│   │   ├── docs-screenshots-zones.spec.ts
│   │   ├── docs-screenshots.spec.ts
│   │   ├── foundation.spec.ts
│   │   ├── helpers.ts
│   │   ├── home.spec.ts
│   │   ├── maps-have-search.spec.ts
│   │   ├── member-offer.spec.ts
│   │   ├── notification-list.spec.ts
│   │   ├── notifications.spec.ts
│   │   ├── offer-address-autocomplete.spec.ts
│   │   ├── offer-flow.spec.ts
│   │   ├── offer-referral.spec.ts
│   │   ├── offer-resume.spec.ts
│   │   ├── offer-sign-up.spec.ts
│   │   ├── offer-waitlist.spec.ts
│   │   ├── offer.spec.ts
│   │   ├── one-map.spec.ts
│   │   ├── payments.spec.ts
│   │   ├── pixels.ts
│   │   ├── plan-self-service.spec.ts
│   │   ├── profile.spec.ts
│   │   ├── properties.spec.ts
│   │   ├── property-location.spec.ts
│   │   ├── property-price.spec.ts
│   │   ├── quote-before-after.spec.ts
│   │   ├── quote-link.spec.ts
│   │   ├── quote-plan-choice.spec.ts
│   │   ├── refer.spec.ts
│   │   ├── root.spec.ts
│   │   ├── route-zone-map.spec.ts
│   │   ├── route-zone-pins.spec.ts
│   │   ├── schedule.spec.ts
│   │   ├── session.spec.ts
│   │   ├── shell.spec.ts
│   │   ├── support.spec.ts
│   │   ├── visit-changes.spec.ts
│   │   ├── visit-history.spec.ts
│   │   ├── walkthrough.spec.ts
│   │   ├── website-crawl.spec.ts
│   │   └── zone-map-view.spec.ts
│   ├── public/
│   │   ├── icons/
│   │   │   ├── apple-touch-icon.png
│   │   │   ├── badge-96.png
│   │   │   ├── icon-192.png
│   │   │   ├── icon-512.png
│   │   │   └── icon-maskable-512.png
│   │   ├── favicon.svg
│   │   ├── manifest.webmanifest
│   │   └── portal-sw.js
│   ├── src/
│   │   ├── assets/
│   │   │   ├── logo-icon.svg
│   │   │   ├── logo-wordmark-black.png
│   │   │   └── logo-wordmark-white.png
│   │   ├── components/
│   │   │   ├── AccountMenu.vue
│   │   │   ├── AppButton.vue
│   │   │   ├── AppCard.vue
│   │   │   ├── AppDatePicker.vue
│   │   │   ├── AppIcon.vue
│   │   │   ├── AsyncState.test.ts
│   │   │   ├── AsyncState.vue
│   │   │   ├── BeforeAfter.test.ts
│   │   │   ├── BeforeAfter.vue
│   │   │   ├── BottomTabBar.vue
│   │   │   ├── brandLogo.test.ts
│   │   │   ├── BrandLogo.vue
│   │   │   ├── ConfirmDialog.vue
│   │   │   ├── CustomerLine.vue
│   │   │   ├── CustomerSelect.vue
│   │   │   ├── ListRow.vue
│   │   │   ├── MapCrosshair.vue
│   │   │   ├── MovingAmount.test.ts
│   │   │   ├── MovingAmount.vue
│   │   │   ├── NotLinkedScreen.test.ts
│   │   │   ├── NotLinkedScreen.vue
│   │   │   ├── PageHeader.vue
│   │   │   ├── SideNav.vue
│   │   │   ├── StatusBadge.vue
│   │   │   ├── SwitchingScreen.test.ts
│   │   │   ├── SwitchingScreen.vue
│   │   │   ├── ThumbPage.vue
│   │   │   ├── ToastMessage.vue
│   │   │   ├── ToggleSwitch.vue
│   │   │   ├── UserAvatar.test.ts
│   │   │   ├── UserAvatar.vue
│   │   │   └── VisitHoldCard.vue
│   │   ├── config/
│   │   │   ├── boot.ts
│   │   │   ├── env.ts
│   │   │   ├── navigation.test.ts
│   │   │   ├── navigation.ts
│   │   │   ├── session.test.ts
│   │   │   └── session.ts
│   │   ├── data/
│   │   │   ├── useBillingDay.test.ts
│   │   │   ├── useBillingDay.ts
│   │   │   ├── useCustomers.test.ts
│   │   │   ├── useCustomers.ts
│   │   │   ├── useFinishSignUp.ts
│   │   │   ├── useGoogleMaps.ts
│   │   │   ├── useGoogleRating.test.ts
│   │   │   ├── useGoogleRating.ts
│   │   │   ├── useHome.test.ts
│   │   │   ├── useHome.ts
│   │   │   ├── useMemberOffer.ts
│   │   │   ├── useNotificationRealtime.ts
│   │   │   ├── useNotifications.ts
│   │   │   ├── useNotificationSettings.test.ts
│   │   │   ├── useNotificationSettings.ts
│   │   │   ├── useOffer.test.ts
│   │   │   ├── useOffer.ts
│   │   │   ├── useOfferFlow.test.ts
│   │   │   ├── useOfferFlow.ts
│   │   │   ├── usePayments.test.ts
│   │   │   ├── usePayments.ts
│   │   │   ├── usePlan.test.ts
│   │   │   ├── usePlan.ts
│   │   │   ├── useProfile.test.ts
│   │   │   ├── useProfile.ts
│   │   │   ├── useProperties.test.ts
│   │   │   ├── useProperties.ts
│   │   │   ├── usePush.ts
│   │   │   ├── useQuote.test.ts
│   │   │   ├── useQuote.ts
│   │   │   ├── useReferral.test.ts
│   │   │   ├── useReferral.ts
│   │   │   ├── useSupport.test.ts
│   │   │   ├── useSupport.ts
│   │   │   ├── useSwitching.ts
│   │   │   └── useVisits.ts
│   │   ├── desk/
│   │   │   └── deskButtons.test.ts
│   │   ├── features/
│   │   │   ├── account/
│   │   │   ├── finish/
│   │   │   ├── home/
│   │   │   ├── install/
│   │   │   ├── notifications/
│   │   │   ├── offer/
│   │   │   ├── promo/
│   │   │   ├── quote/
│   │   │   ├── schedule/
│   │   │   ├── shell/
│   │   │   └── support/
│   │   ├── layouts/
│   │   │   └── AppShell.vue
│   │   ├── router/
│   │   │   └── index.ts
│   │   ├── services/
│   │   │   ├── measure/
│   │   │   ├── api.ts
│   │   │   ├── clipboard.test.ts
│   │   │   ├── clipboard.ts
│   │   │   ├── mockApi.ts
│   │   │   ├── noMockImports.test.ts
│   │   │   └── promoApi.ts
│   │   ├── types/
│   │   │   ├── index.ts
│   │   │   ├── keys.json
│   │   │   └── keys.test.ts
│   │   ├── App.vue
│   │   ├── brandOpacity.test.ts
│   │   ├── index.css
│   │   ├── main.ts
│   │   └── vite-env.d.ts
│   ├── .claudeignore
│   ├── .gitattributes
│   ├── .gitignore
│   ├── .mise.toml
│   ├── index.html
│   ├── package-lock.json
│   ├── package.json
│   ├── playwright.config.ts
│   ├── postcss.config.js
│   ├── README.md
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
├── portal/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── plan.py
│   │   ├── portal.py
│   │   ├── promo.py
│   │   ├── rollout.py
│   │   ├── staff.py
│   │   ├── visit_schedule.py
│   │   └── whatsapp.py
│   ├── config/
│   │   └── __init__.py
│   ├── evergro/
│   │   ├── dashboard_chart/
│   │   │   ├── waitlist_by_suburb/
│   │   │   └── __init__.py
│   │   ├── doctype/
│   │   │   ├── area_rate_slice/
│   │   │   ├── campaign_deal/
│   │   │   ├── campaign_question/
│   │   │   ├── customer_notification_setting/
│   │   │   ├── customer_referral/
│   │   │   ├── evergro_portal_settings/
│   │   │   ├── lawn_area_band/
│   │   │   ├── lawn_area_band_plan/
│   │   │   ├── offer_package_option/
│   │   │   ├── price_increase/
│   │   │   ├── price_increase_customer/
│   │   │   ├── price_increase_rate/
│   │   │   ├── route_zone/
│   │   │   ├── service_visit/
│   │   │   ├── service_visit_crew_member/
│   │   │   ├── service_visit_task/
│   │   │   ├── web_push_subscription/
│   │   │   └── __init__.py
│   │   ├── module_onboarding/
│   │   │   ├── evergro_setup/
│   │   │   └── __init__.py
│   │   ├── number_card/
│   │   │   ├── active_subscriptions/
│   │   │   ├── cards_expiring_next_month/
│   │   │   ├── payments_failed_this_month/
│   │   │   ├── portal_logins/
│   │   │   ├── quotes_accepted_this_month/
│   │   │   ├── quotes_open/
│   │   │   ├── visits_skipped_or_rescheduled_this_month/
│   │   │   ├── visits_this_week/
│   │   │   ├── waitlist_leads/
│   │   │   └── __init__.py
│   │   ├── onboarding_step/
│   │   │   ├── add_the_company_phone_and_whatsapp/
│   │   │   ├── check_the_area_rate_limits_and_minimums/
│   │   │   ├── check_the_map_key/
│   │   │   ├── check_the_packages/
│   │   │   ├── choose_who_follows_up/
│   │   │   ├── draw_your_route_zones/
│   │   │   ├── invite_your_customers/
│   │   │   ├── price_the_add_ons/
│   │   │   ├── set_customer_defaults/
│   │   │   ├── set_the_area_prices/
│   │   │   ├── set_the_crew_and_the_target_rate/
│   │   │   ├── write_your_offer_questions/
│   │   │   └── __init__.py
│   │   ├── report/
│   │   │   ├── package_prices/
│   │   │   ├── portal_rollout/
│   │   │   ├── properties_by_zone/
│   │   │   ├── visits_on_hold/
│   │   │   ├── visits_to_close/
│   │   │   ├── waitlist_by_area/
│   │   │   └── __init__.py
│   │   ├── workspace/
│   │   │   ├── evergro/
│   │   │   └── __init__.py
│   │   └── __init__.py
│   ├── fixtures/
│   │   ├── custom_field.json
│   │   ├── notification_type.json
│   │   ├── print_format.json
│   │   ├── property_setter.json
│   │   ├── role.json
│   │   ├── workflow.json
│   │   ├── workflow_action_master.json
│   │   └── workflow_state.json
│   ├── overrides/
│   │   ├── __init__.py
│   │   ├── item_price.py
│   │   ├── quotation.py
│   │   └── subscription.py
│   ├── patches/
│   │   ├── __init__.py
│   │   ├── add_approved_service_terms.py
│   │   ├── add_clean_up_after_a_month.py
│   │   ├── add_quote_decline_and_prepay.py
│   │   ├── branded_originals.json
│   │   ├── copy_contact_profile_to_user.py
│   │   ├── delete_orphan_quote_share_keys.py
│   │   ├── earlier_originals.json
│   │   ├── enable_email_login_link.py
│   │   ├── fill_missing_offer_slugs.py
│   │   ├── fill_portal_settings_defaults.py
│   │   ├── fill_staff_signatures.py
│   │   ├── fix_offer_terms_billing_day.py
│   │   ├── give_whatsapp_templates_buttons.py
│   │   ├── hide_sent_via_footer.py
│   │   ├── import_wordpress_blog.py
│   │   ├── make_custom_description_optional.py
│   │   ├── make_plan_items.py
│   │   ├── make_quotation_approval_workflow.py
│   │   ├── make_vapid_keys.py
│   │   ├── make_waitlist_lead_status.py
│   │   ├── migrate_crm_leads_to_erpnext_leads.py
│   │   ├── move_lawn_outline_to_shapes.py
│   │   ├── move_service_addresses_to_service_type.py
│   │   ├── move_slice_rates_to_item_prices.py
│   │   ├── move_standard_visit_items.py
│   │   ├── name_lead_sources_after_campaigns.py
│   │   ├── prune_portal_settings.py
│   │   ├── queue_front_images.py
│   │   ├── refresh_offer_questions_and_standard_page.py
│   │   ├── refresh_robots_rules.py
│   │   ├── remove_also_notify.py
│   │   ├── remove_campaign_customer_group_reward.py
│   │   ├── remove_catch_up_settings.py
│   │   ├── remove_dog_access_answer.py
│   │   ├── remove_quote_follow_up_day_14.py
│   │   ├── remove_rain_off.py
│   │   ├── remove_records.py
│   │   ├── remove_referral_base_url.py
│   │   ├── remove_second_email_footer.py
│   │   ├── remove_visit_credit.py
│   │   ├── remove_whatsapp_switch.py
│   │   ├── remove_winter_closure.py
│   │   ├── replace_guessable_offer_slugs.py
│   │   ├── retire_weed_and_hedge_add_ons.py
│   │   ├── rewrite_messages_in_one_voice.py
│   │   ├── rewrite_offer_questions_as_conversation.py
│   │   ├── rewrite_whatsapp_templates_in_one_voice.py
│   │   ├── save_notification_defaults.py
│   │   ├── seed_minimum_visit_prices.py
│   │   ├── seed_offer_catalogue.py
│   │   ├── seed_offer_subscription_plans.py
│   │   ├── seed_package_options.py
│   │   ├── seed_property_packages.py
│   │   ├── seed_public_holidays.py
│   │   ├── seed_referral_campaign.py
│   │   ├── seed_spring_special_questions.py
│   │   ├── seed_spring_special_terms.py
│   │   ├── seed_standard_terms.py
│   │   ├── seed_visit_tasks.py
│   │   ├── seed_yearly_subscription_plans.py
│   │   ├── send_branded_messages.py
│   │   ├── set_access_notes_limit.py
│   │   ├── set_annual_discount_default.py
│   │   ├── set_call_out_minimum_100.py
│   │   ├── set_card_check_amount.py
│   │   ├── set_clean_up_percent_default.py
│   │   ├── set_customer_defaults.py
│   │   ├── set_desk_brand_assets.py
│   │   ├── set_no_billing_day_limit.py
│   │   ├── set_package_contents_and_names.py
│   │   ├── set_password_link_expiry.py
│   │   ├── set_residential_customer_group.py
│   │   ├── set_sign_up_follow_up_days.py
│   │   ├── set_standard_position_70.py
│   │   ├── set_up_public_website.py
│   │   ├── set_visit_change_defaults.py
│   │   ├── simplify_robots_rules.py
│   │   ├── switch_off_quote_approval.py
│   │   └── voice_originals.json
│   ├── public/
│   │   ├── css/
│   │   │   ├── brand.css
│   │   │   ├── lawn_measure.bundle.css
│   │   │   ├── site.css
│   │   │   └── site_pages.css
│   │   ├── fonts/
│   │   │   └── outfit-latin.woff2
│   │   ├── images/
│   │   │   ├── questions/
│   │   │   ├── site/
│   │   │   ├── social/
│   │   │   ├── Logo Icon White.png
│   │   │   ├── Logo Landscape Black.png
│   │   │   ├── Logo Landscape White.png
│   │   │   ├── logo-icon.svg
│   │   │   ├── logo-wordmark-black.png
│   │   │   └── logo-wordmark-white.png
│   │   └── js/
│   │       ├── address.js
│   │       ├── clear_wordpress_storage.js
│   │       ├── customer_list.js
│   │       ├── lawn_measure.bundle.ts
│   │       ├── quick_quote.js
│   │       ├── quotation.js
│   │       ├── route_zone_map.bundle.ts
│   │       ├── subscription.js
│   │       ├── todo.js
│   │       └── zone_map_view.bundle.ts
│   ├── records/
│   │   ├── email_template.json
│   │   └── notification.json
│   ├── services/
│   │   ├── whatsapp/
│   │   │   ├── __init__.py
│   │   │   ├── answers.py
│   │   │   ├── consent.py
│   │   │   ├── follow_up.py
│   │   │   ├── incoming.py
│   │   │   ├── links.py
│   │   │   ├── marks.py
│   │   │   ├── records.py
│   │   │   ├── replies.py
│   │   │   ├── send.py
│   │   │   └── wording.py
│   │   ├── __init__.py
│   │   ├── amendments.py
│   │   ├── area_open.py
│   │   ├── area_pricing.py
│   │   ├── area_rates.py
│   │   ├── before_after.py
│   │   ├── billing_day.py
│   │   ├── billing_events.py
│   │   ├── birthday_month.py
│   │   ├── blog_approval.py
│   │   ├── blog_images.py
│   │   ├── card_prompt.py
│   │   ├── contact_form.py
│   │   ├── crm_lead_migration.py
│   │   ├── custom_price.py
│   │   ├── customer.py
│   │   ├── customer_defaults.py
│   │   ├── customer_notifications.py
│   │   ├── dispatcher.py
│   │   ├── drawing_check.py
│   │   ├── email_design.py
│   │   ├── email_shell.py
│   │   ├── first_invoice_discount.py
│   │   ├── front_image.py
│   │   ├── google_rating.py
│   │   ├── home.py
│   │   ├── lawn_shapes.py
│   │   ├── lead_customer.py
│   │   ├── lead_messages.py
│   │   ├── lead_party.py
│   │   ├── login_link.py
│   │   ├── login_security.py
│   │   ├── member_offer_plans.py
│   │   ├── member_offers.py
│   │   ├── message_blocks.py
│   │   ├── message_email.py
│   │   ├── message_whatsapp.py
│   │   ├── minimum_visit_seed.py
│   │   ├── naming.py
│   │   ├── notification_events.py
│   │   ├── notification_versions.py
│   │   ├── notifications.py
│   │   ├── offer_catalogue.py
│   │   ├── offer_flow.py
│   │   ├── offer_pricing.py
│   │   ├── offer_property.py
│   │   ├── offer_questions.py
│   │   ├── offer_quote.py
│   │   ├── offer_sign_up.py
│   │   ├── offer_subscription.py
│   │   ├── offers.py
│   │   ├── once_off_order.py
│   │   ├── package_migration.py
│   │   ├── package_option_seed.py
│   │   ├── package_options.py
│   │   ├── package_parts.py
│   │   ├── package_price.py
│   │   ├── package_update.py
│   │   ├── password.py
│   │   ├── payment_alert.py
│   │   ├── payments.py
│   │   ├── photo_sync.py
│   │   ├── plan_access.py
│   │   ├── plan_change.py
│   │   ├── plan_end.py
│   │   ├── plan_figures.py
│   │   ├── plan_pause.py
│   │   ├── plan_upgrade.py
│   │   ├── prepay_balance.py
│   │   ├── prepay_expiry.py
│   │   ├── price_guard.py
│   │   ├── price_increase.py
│   │   ├── price_notice.py
│   │   ├── pricing.py
│   │   ├── profile.py
│   │   ├── profile_picture.py
│   │   ├── properties.py
│   │   ├── property_location.py
│   │   ├── property_plan.py
│   │   ├── property_quotation.py
│   │   ├── public_holidays.py
│   │   ├── push.py
│   │   ├── quick_quote.py
│   │   ├── quote_accept.py
│   │   ├── quote_approval.py
│   │   ├── quote_choices.py
│   │   ├── quote_decline.py
│   │   ├── quote_follow_up.py
│   │   ├── quote_link.py
│   │   ├── quote_portal.py
│   │   ├── quote_prices.py
│   │   ├── quote_pricing.py
│   │   ├── quote_print.py
│   │   ├── rate_card.py
│   │   ├── referral_signup.py
│   │   ├── referrals.py
│   │   ├── resume_link.py
│   │   ├── review_ask.py
│   │   ├── rollout.py
│   │   ├── route_zones.py
│   │   ├── serializers.py
│   │   ├── service_names.py
│   │   ├── setup_guide.py
│   │   ├── shipped_records.py
│   │   ├── sign_up_blockers.py
│   │   ├── sign_up_chase.py
│   │   ├── sign_up_lock.py
│   │   ├── sign_up_payment.py
│   │   ├── sign_up_restart.py
│   │   ├── staff_signature.py
│   │   ├── subscription_discount.py
│   │   ├── support.py
│   │   ├── verified_price.py
│   │   ├── visit_budget.py
│   │   ├── visit_change_alerts.py
│   │   ├── visit_change_raven.py
│   │   ├── visit_changes.py
│   │   ├── visit_closing.py
│   │   ├── visit_hold.py
│   │   ├── visit_plan_swap.py
│   │   ├── visit_progress.py
│   │   ├── visit_reminder.py
│   │   ├── visit_schedule.py
│   │   ├── visit_tasks.py
│   │   ├── visits.py
│   │   ├── waitlist.py
│   │   ├── welcome_email.py
│   │   ├── zone_change.py
│   │   ├── zone_map.py
│   │   ├── zone_properties.py
│   │   └── zone_windows.py
│   ├── templates/
│   │   ├── emails/
│   │   │   ├── evergro_footer.html
│   │   │   ├── evergro_header.html
│   │   │   ├── evergro_sender_card.html
│   │   │   └── standard.html
│   │   ├── includes/
│   │   │   ├── footer/
│   │   │   └── navbar/
│   │   ├── pages/
│   │   │   └── __init__.py
│   │   ├── site/
│   │   │   ├── brand.html
│   │   │   ├── footer.html
│   │   │   ├── header.html
│   │   │   ├── macros.html
│   │   │   ├── page.html
│   │   │   └── social_icon.html
│   │   └── __init__.py
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── dev_session.py
│   │   ├── dispatcher_utils.py
│   │   ├── e2e_notifications_seed.py
│   │   ├── e2e_plan_seed.py
│   │   ├── e2e_seed.py
│   │   ├── e2e_visit_changes_seed.py
│   │   ├── lead_notes.py
│   │   ├── package_utils.py
│   │   ├── payment_utils.py
│   │   ├── plan_utils.py
│   │   ├── qa_users.py
│   │   ├── rollout_utils.py
│   │   ├── seed_before_after.py
│   │   ├── test_add_on_prices.py
│   │   ├── test_address_search.py
│   │   ├── test_amendments.py
│   │   ├── test_api_guard.py
│   │   ├── test_area_open.py
│   │   ├── test_area_pricing.py
│   │   ├── test_before_after.py
│   │   ├── test_billing_day.py
│   │   ├── test_billing_day_api.py
│   │   ├── test_birthday_month.py
│   │   ├── test_boot.py
│   │   ├── test_brand_assets.py
│   │   ├── test_branded_emails.py
│   │   ├── test_card_prompt.py
│   │   ├── test_card_update.py
│   │   ├── test_checkout_owner.py
│   │   ├── test_crm_lead_migration.py
│   │   ├── test_custom_price.py
│   │   ├── test_customer_defaults.py
│   │   ├── test_customer_lookup.py
│   │   ├── test_customer_messages.py
│   │   ├── test_customer_notifications.py
│   │   ├── test_dispatcher.py
│   │   ├── test_email_dark_mode.py
│   │   ├── test_email_shell.py
│   │   ├── test_evergro_dashboard.py
│   │   ├── test_first_invoice_discount.py
│   │   ├── test_fixtures.py
│   │   ├── test_front_image.py
│   │   ├── test_google_rating.py
│   │   ├── test_home.py
│   │   ├── test_indexing.py
│   │   ├── test_journey_messages.py
│   │   ├── test_lead_quote.py
│   │   ├── test_licence.py
│   │   ├── test_login_security.py
│   │   ├── test_member_offer_plans.py
│   │   ├── test_member_offers.py
│   │   ├── test_message_whatsapp.py
│   │   ├── test_missing_price.py
│   │   ├── test_name_lead_sources_patch.py
│   │   ├── test_naming.py
│   │   ├── test_notification_events.py
│   │   ├── test_notification_events_more.py
│   │   ├── test_notifications.py
│   │   ├── test_offer_api.py
│   │   ├── test_offer_clean_up_rule.py
│   │   ├── test_offer_flow.py
│   │   ├── test_offer_pricing.py
│   │   ├── test_offer_sign_up.py
│   │   ├── test_offer_subscription.py
│   │   ├── test_offer_waitlist.py
│   │   ├── test_offers.py
│   │   ├── test_once_off_order.py
│   │   ├── test_one_line_invoice.py
│   │   ├── test_one_line_quote.py
│   │   ├── test_orphan_share_keys_patch.py
│   │   ├── test_owner_review.py
│   │   ├── test_package_migration.py
│   │   ├── test_package_price.py
│   │   ├── test_package_update.py
│   │   ├── test_paid_per_visit.py
│   │   ├── test_password.py
│   │   ├── test_patches.py
│   │   ├── test_payment_alert.py
│   │   ├── test_payments.py
│   │   ├── test_photo_sync.py
│   │   ├── test_plan_end.py
│   │   ├── test_plan_pills.py
│   │   ├── test_plan_self_service.py
│   │   ├── test_plan_upgrade.py
│   │   ├── test_prepay_expiry.py
│   │   ├── test_price_increase.py
│   │   ├── test_pricing_reader.py
│   │   ├── test_profile.py
│   │   ├── test_profile_picture.py
│   │   ├── test_properties.py
│   │   ├── test_properties_by_zone.py
│   │   ├── test_property_location.py
│   │   ├── test_property_packages.py
│   │   ├── test_property_plan.py
│   │   ├── test_property_quotation.py
│   │   ├── test_public_holidays.py
│   │   ├── test_push.py
│   │   ├── test_quote_approval.py
│   │   ├── test_quote_choices.py
│   │   ├── test_quote_follow_up.py
│   │   ├── test_quote_follow_up_sender.py
│   │   ├── test_quote_link.py
│   │   ├── test_quote_page.py
│   │   ├── test_referral_sign_up.py
│   │   ├── test_referrals.py
│   │   ├── test_review_ask.py
│   │   ├── test_rollout.py
│   │   ├── test_rollout_api.py
│   │   ├── test_rollout_invite.py
│   │   ├── test_route_zones.py
│   │   ├── test_routing.py
│   │   ├── test_seed_existing_add_ons.py
│   │   ├── test_seo_titles.py
│   │   ├── test_serializers.py
│   │   ├── test_service_names.py
│   │   ├── test_service_visit.py
│   │   ├── test_setup_guide.py
│   │   ├── test_sign_up_chase.py
│   │   ├── test_sign_up_lock.py
│   │   ├── test_sign_up_payment.py
│   │   ├── test_staff_signature.py
│   │   ├── test_subscription_checkout.py
│   │   ├── test_subscription_discount.py
│   │   ├── test_subscription_override.py
│   │   ├── test_support.py
│   │   ├── test_verified_price.py
│   │   ├── test_visit_budget.py
│   │   ├── test_visit_changes.py
│   │   ├── test_visit_closing.py
│   │   ├── test_visit_hold.py
│   │   ├── test_visit_moves.py
│   │   ├── test_visit_permissions.py
│   │   ├── test_visit_progress.py
│   │   ├── test_visit_reminder_todo.py
│   │   ├── test_visit_schedule.py
│   │   ├── test_visit_tasks.py
│   │   ├── test_visits_api.py
│   │   ├── test_voice.py
│   │   ├── test_waitlist_report.py
│   │   ├── test_walkthrough_seed.py
│   │   ├── test_website.py
│   │   ├── test_website_seo.py
│   │   ├── test_whatsapp_replies.py
│   │   ├── test_whatsapp_templates.py
│   │   ├── test_zone_change.py
│   │   ├── test_zone_map.py
│   │   ├── test_zone_window.py
│   │   ├── utils.py
│   │   ├── visit_utils.py
│   │   ├── walkthrough_seed.py
│   │   └── whatsapp_utils.py
│   ├── website/
│   │   ├── blog_import/
│   │   │   ├── images/
│   │   │   ├── post.json
│   │   │   └── the-secret-to-a-greener-lawn-in-south-african-summers.html
│   │   ├── doctype/
│   │   │   └── blog_post/
│   │   ├── pages/
│   │   │   ├── privacy.html
│   │   │   └── terms-and-conditions.html
│   │   ├── __init__.py
│   │   ├── blog.py
│   │   ├── context.py
│   │   ├── crawlers.py
│   │   ├── gone.py
│   │   ├── images.py
│   │   ├── indexing.py
│   │   ├── missing.py
│   │   ├── offer_page.py
│   │   ├── policy.py
│   │   ├── seo.py
│   │   ├── service_worker.py
│   │   ├── site_map.py
│   │   └── titles.py
│   ├── www/
│   │   ├── portal/
│   │   │   ├── index.html
│   │   │   └── index.py
│   │   ├── 404.html
│   │   ├── 404.py
│   │   ├── about.html
│   │   ├── about.py
│   │   ├── blog_list.html
│   │   ├── blog_list.py
│   │   ├── contact.html
│   │   ├── contact.py
│   │   ├── gone.html
│   │   ├── gone.py
│   │   ├── index.html
│   │   ├── index.py
│   │   ├── login.html
│   │   ├── login.py
│   │   ├── privacy.html
│   │   ├── privacy.py
│   │   ├── projects.html
│   │   ├── projects.py
│   │   ├── refer.html
│   │   ├── refer.py
│   │   ├── services.html
│   │   ├── services.py
│   │   ├── site-map.html
│   │   ├── site_map.py
│   │   ├── terms-and-conditions.html
│   │   └── terms_and_conditions.py
│   ├── __init__.py
│   ├── hooks.py
│   ├── install.py
│   ├── modules.txt
│   ├── patches.txt
│   ├── permissions.py
│   └── routing.py
├── scripts/
│   ├── generate_third_party.py
│   ├── generate_tree.py
│   ├── seed_test_users.sh
│   ├── test_generate_tree.py
│   └── to_webp.py
├── specs/
│   ├── assets/
│   │   ├── 068/
│   │   │   ├── shots/
│   │   │   ├── copy-deck.md
│   │   │   ├── render_emails.py
│   │   │   ├── rendered-emails.md
│   │   │   └── rendered-whatsapp.md
│   │   ├── 069/
│   │   │   ├── home-on-hold-desktop.png
│   │   │   ├── home-on-hold-phone.png
│   │   │   ├── schedule-on-hold-desktop.png
│   │   │   ├── schedule-on-hold-phone.png
│   │   │   ├── screenshots.mjs
│   │   │   └── visit-on-hold-phone.png
│   │   ├── 070/
│   │   │   └── production-rehearsal.md
│   │   ├── 071/
│   │   │   ├── home-save-card-desktop.png
│   │   │   └── home-save-card-phone.png
│   │   ├── 072/
│   │   │   ├── evergro-dispatcher-desk-light.webp
│   │   │   ├── home-arrived-desktop-light.webp
│   │   │   ├── home-arrived-phone-light.webp
│   │   │   ├── route-zone-windows-desk-light.webp
│   │   │   ├── schedule-confirming-desktop-light.webp
│   │   │   ├── schedule-confirming-phone-light.webp
│   │   │   ├── visit-confirming-desktop-light.webp
│   │   │   ├── visit-confirming-phone-light.webp
│   │   │   ├── visits-to-close-desk-dark.webp
│   │   │   ├── visits-to-close-desk-light.webp
│   │   │   └── visits-todo-desk-light.webp
│   │   ├── 073/
│   │   │   ├── home-declined-desktop.webp
│   │   │   ├── home-declined-phone.webp
│   │   │   ├── home-overdue-desktop.webp
│   │   │   ├── home-overdue-phone.webp
│   │   │   ├── sign-up-cancelled-desktop.webp
│   │   │   └── sign-up-cancelled-phone.webp
│   │   ├── 074/
│   │   │   ├── calendar-states-phone.webp
│   │   │   ├── cancelled-sign-up-phone.webp
│   │   │   ├── customer-walkthrough.md
│   │   │   ├── disabled-before-phone.webp
│   │   │   ├── finish-sign-up-before-phone.webp
│   │   │   ├── home-declined-phone.webp
│   │   │   ├── home-on-hold-phone.webp
│   │   │   ├── home-two-overdue-desk.webp
│   │   │   ├── no-first-name-after-phone.webp
│   │   │   ├── no-first-name-before-phone.webp
│   │   │   └── pause-cancelled-still-skipped-before-phone.webp
│   │   ├── 075/
│   │   │   ├── held-visit.webp
│   │   │   ├── plan-missing-for-visits.webp
│   │   │   ├── reply-composer-signature.webp
│   │   │   ├── sales-user-no-workspace.webp
│   │   │   ├── staff-walkthrough.md
│   │   │   └── visit-list-no-window-or-crew.webp
│   │   ├── notification-desktop-ui.png
│   │   ├── notification-desktop-with-new-notification.png
│   │   ├── notification-mobile-with-new-notification.png
│   │   ├── notification-ui-mockup.png
│   │   └── promo-full-screen.png
│   ├── done/
│   │   ├── 001-login-landing-and-root-routing.md
│   │   ├── 002-frontend-foundation-and-config.md
│   │   ├── 003-customer-api-and-security.md
│   │   ├── 004-app-shell-and-navigation.md
│   │   ├── 005-home.md
│   │   ├── 006-schedule-and-service-visits.md
│   │   ├── 007-account-profile-and-password.md
│   │   ├── 008-properties.md
│   │   ├── 009-payments.md
│   │   ├── 010-referrals.md
│   │   ├── 011-notification-settings.md
│   │   ├── 012-support.md
│   │   ├── 013-promo-onboarding.md
│   │   ├── 014-rename-app.md
│   │   ├── 015-photo-sync.md
│   │   ├── 016-billing-day.md
│   │   ├── 017-portal-rollout.md
│   │   ├── 018-senders-obey-notification-settings.md
│   │   ├── 019-area-pricing-and-property-pin.md
│   │   ├── 020-quote-follow-up.md
│   │   ├── 021-route-zones-and-visits.md
│   │   ├── 022-record-naming.md
│   │   ├── 023-property-front-image.md
│   │   ├── 024-campaign-offers.md
│   │   ├── 025-offer-packages-and-questions.md
│   │   ├── 026-offer-conversation-and-recommendation.md
│   │   ├── 027-waitlist-outside-our-zones.md
│   │   ├── 028-prices-from-a-verified-property.md
│   │   ├── 029-offer-sign-up.md
│   │   ├── 030-maps-read-only-and-place-search.md
│   │   ├── 031-staff-setup-guide.md
│   │   ├── 032-referral-sign-up-through-the-offer.md
│   │   ├── 033-member-offers-and-birthday-month.md
│   │   ├── 034-zones-in-daily-use.md
│   │   ├── 041-owner-review-fixes.md
│   │   ├── 042-skip-and-reschedule-visits.md
│   │   ├── 045-owner-fixes-2026-12-04.md
│   │   ├── 046-customer-defaults.md
│   │   ├── 047-address-autocomplete.md
│   │   ├── 048-offer-flow-round-5.md
│   │   ├── 049-notifications-offers-and-mobile-landing.md
│   │   ├── 050-quotation-page.md
│   │   ├── 051-zone-map-view.md
│   │   ├── 052-price-page-and-totals.md
│   │   ├── 053-amend-instead-of-edit.md
│   │   ├── 054-zone-map-labels.md
│   │   ├── 055-quote-before-after.md
│   │   ├── 056-visits-never-deleted.md
│   │   ├── 057-walk-through.md
│   │   ├── 058-one-domain-website-and-blog.md
│   │   ├── 059-seo-and-licence.md
│   │   └── 060-plan-pills.md
│   ├── 035-quote-link-page.md
│   ├── 036-installable-portal-and-push.md
│   ├── 037-one-charge-on-the-billing-day.md
│   ├── 038-production-go-live.md
│   ├── 039-google-rating-on-our-pages.md
│   ├── 040-end-to-end-walk-through-and-polish.md
│   ├── 043-sign-up-payment-choice.md
│   ├── 044-notifications-and-push.md
│   ├── 061-customer-journey.md
│   ├── 062-erpnext-lead.md
│   ├── 064-pay-before-portal.md
│   ├── 065-pause-and-upgrade.md
│   ├── 066-voice.md
│   ├── 067-desk-cancel-visits.md
│   ├── 068-branded-messages.md
│   ├── 069-hold-visits-when-overdue.md
│   ├── 070-one-line-per-package.md
│   ├── 071-save-card-prompt.md
│   ├── 072-visits-have-an-owner.md
│   ├── 073-home-payment-alert.md
│   ├── 076-paid-per-visit.md
│   ├── _template.md
│   ├── data-model.md
│   ├── decisions-2026-12-02.md
│   ├── decisions-2026-12-22.md
│   └── README.md
├── .editorconfig
├── .eslintrc
├── .gitignore
├── .pre-commit-config.yaml
├── AGENTS.md
├── ARCHITECTURE.md
├── CLAUDE.md
├── DOCS.md
├── LICENSE
├── package.json
├── pyproject.toml
├── README.md
├── THIRD-PARTY.md
└── yarn.lock
```
<!-- tree:end -->

## Source of truth

- Decisions and plans: [`specs/`](specs/README.md)
- Doctypes and custom fields: [`specs/data-model.md`](specs/data-model.md), then `portal/evergro/doctype/` and `portal/fixtures/`
- API response shapes: `frontend/src/types/index.ts`
- Rules for agents: [`AGENTS.md`](AGENTS.md). Rules for docs: [`DOCS.md`](DOCS.md)
