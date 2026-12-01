# Referrals

Date: 2026-12-01
Status: **Phases 1 to 4 done and merged into `main` (`3ad1291`, 2026-12-01). Phase 5 (the friend's page) in progress on `fix/owner-review-2026-12-01`.** Creates `Customer Referral`, the referral settings and the discount sync.

## Problem

`ReferView` shows a referral code, a link, a goal, rewards and a list of referred friends, all fake. The mockup pays cash rewards. The owner chose a different offer on 2026-12-01 (roadmap "Scale to branches").

## Goal

A customer sees their own code and link, each friend's status, and the discount they get on their standard visit. The discount reaches their invoice without anyone typing it in.

## The offer

- A new neighbour's first cut is free, unless the lawn needs a clean-up first. Then the clean-up is charged and the cut is not free.
- The referrer gets 10% off their standard visit (mow, edge, blow) for each **active** referred customer. It stacks up to 100%. Add-ons (weed control, beds, fertiliser) are never discounted.
- The discount pauses while that referred customer is overdue, and comes back when they pay. It ends when they leave.
- Residential customers only. The terms are shown on the Refer a Friend screen in plain words.

## What the mockup has

`ReferralSummary { code, url, goal, rewardPerReferral, bonus, referrals: [{ name, month, status, reward }] }`. Route `/portal/account/refer`. The goal, rewards and bonus go. The ring now shows the discount earned out of 100%.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Code | `Customer.custom_referral_code`, created the first time the customer opens Refer a friend. Same code every time. First name in capitals plus three digits, checked unique (`LINDIWE284`) |
| 2 | Link | The site's own public page: `<site URL>/refer/<code>` (phase 5). The old `referral_base_url` setting is removed |
| 3 | Referral row | One `Customer Referral` per friend. Staff create it by hand until spec 013 does (see the guide). Stored status is `Pending` or `Signed up` (a customer is linked) |
| 4 | Friend status shown | Worked out, never stored: `Pending` (not signed up, no live subscription, or no invoice paid yet), `Active` (live subscription, at least one paid invoice and nothing overdue), `Paused` (paid before, now an invoice overdue), `Ended` (signed up, no live subscription any more). A live subscription has status `Active`, `Past Due Date` or `Unpaid`. Overdue means a submitted Sales Invoice with an outstanding amount and a due date before today |
| 5 | Discount | `percent = min(cap, per_friend x number of Active friends)`. Settings: `referral_percent_per_friend` (10), `referral_percent_cap` (100) |
| 6 | Where the discount lives | Standard ERPNext: `additional_discount_amount` on the referrer's live `Subscription`, which ERPNext copies to each invoice it raises. No custom pricing logic and no Pricing Rule, because a Pricing Rule is not applied to subscription invoices |
| 7 | Standard visit only | The amount is `percent x` the plan cost of the subscription's standard-visit lines. A line is standard when its Item is in the Item Group named by `referral_item_group` (setting). Add-on lines are left out. An empty setting means no discount and the sync says so in the Error Log |
| 8 | Who keeps it right | `portal.services.referrals.sync_discounts` owns `additional_discount_amount` on the subscriptions of every customer who is a referrer (a customer with at least one referral row). It runs daily and when a referral row is saved. Staff must not type a discount on those subscriptions. A referrer with no active friend is set back to 0 |
| 9 | First cut free | No new code. A new neighbour's first cut is free by the office's existing first-cut discount on the subscription's first invoice (`frappe_paystack` shows it in the pay-link email). The office skips it when the lawn needs a clean-up first. Spec 013 will automate it |
| 10 | Residential only | The sync skips a referrer in a Commercial Customer Group (the `frappe_paystack` setting, read by `frappe_paystack.utils.customer_kind.is_commercial`; the portal needs `frappe_paystack` anyway) |
| 11 | Reward of a campaign referral (assumed, confirm) | The reward lives on the Campaign fields of spec 024 (`custom_reward_type`, `custom_reward_value`, `custom_referral_percent`, `custom_referral_cap`); without a campaign the portal settings apply. The referrer's discount keeps using the subscription's `additional_discount_amount` as built (Phase 3), because Pricing Rules do not apply to subscription invoices |
| 12 | The guided flow (assumed, confirm) | In the Vue app, step by step like the promo: offer (`/refer/<code>`, or `/offer/<campaign>?ref=<code>`, spec 024), the steps reusing the views in `features/promo` under `/offer/<campaign>/...` (owner, 2026-12-01), property search and pin, measure (reuse `MeasureView` and `services/measure`), price and plan from the per-m² rates (`area_pricing.get_area_price`; "we will quote you" when no rates), then details and account. The map key for guests comes from a new guest method limited to this flow and rate limited (like spec 013 Decision 15) |
| 13 | What sign-up creates (assumed, confirm) | The CRM Lead (named `CRM-LD-<code>` by spec 022: set `address_line1` and `city` on the lead before insert), the Customer (with `address_line1` and `city` so it is named by the code), the Address with the pin and shapes, the portal login as spec 017 makes it (`portal.services.rollout`), and the Pending `Customer Referral`. No Subscription: staff make it once the quote is confirmed |
| 14 | Rules kept (assumed, confirm) | POPIA: only the referrer's first name is shown, the friend agrees to be contacted, nothing about the referrer is returned for an unknown code. Anti-abuse: the 10 an hour rate limit, lead dedupe by phone and email, no self-referral (same phone or email as the referrer), one Pending referral per friend. Measure lock: a guest measures only their own new Address before sign-up; after staff tick **Verified by staff** it is read only |

## Data

- `Customer Referral`: `referrer` (Link Customer, required), `referred_name` (Data, required), `referred_customer` (Link Customer, unique, empty until sign-up), `status` (`Pending`, `Signed up`), `referred_on` (Date, default today).
- `Evergro Portal Settings`: `referral_base_url` (`evergro.co.za/refer`), `referral_percent_per_friend` (10), `referral_percent_cap` (100), `referral_item_group` (Link Item Group). The old `referral_goal`, `referral_reward` and `referral_bonus` are not created.
- `Customer.custom_referral_code` (Data, unique, read only).

The API returns `ReferralSummary { code, url, percentPerFriend, maxPercent, currentPercent, referrals: [{ name, month, status, percent }] }`, `status` being `Pending`, `Active`, `Paused` or `Ended` and `percent` what that friend adds (0 unless Active).

## Phases

### Phase 1: doctype, settings and code

- `Customer Referral`, the settings fields, the custom field fixture, `get_or_create_code`, `get_referral` with an empty list, the API method, the types.
- Automatic: the doctype refuses itself as referrer, a duplicate referred customer and `Signed up` without a customer; the same code twice; two customers named alike get different codes; the API never returns another customer's code.

### Phase 2: friends and the discount

- Friend status, discount percent, the list in `get_referral`.
- Automatic: each status; the cap at 100; paused while overdue, back after paying; only the session customer's referrals.

### Phase 3: apply it to the subscription

- `sync_discounts`, the daily hook and the save hook.
- Automatic: 10% of the standard lines only; an add-on line is not discounted; 0 again when the friend leaves; a second run changes nothing; empty `referral_item_group` logs and changes nothing; a commercial referrer is skipped.
- By hand on `evergro.local`: make a referrer and a friend with subscriptions, run the sync, read the generated invoice's discount.

### Phase 4: screen and docs

- `ReferView` reads `useReferral`. The ring, the three figures and the terms. Playwright: the code, link, copy button, one friend of each status. Screenshots (phone, laptop) and the guide, including how staff create a referral by hand.

### Phase 5: the friend's page (owner, 2026-12-01)

The shared link used `evergro.co.za/refer`, a page that does not exist. The link now opens `/refer/<code>` on the ERP site.

- **Page:** `portal/www/refer.html` (Jinja, public by design like `/`), routed by `website_route_rules` `/refer/<code>`. It says "<referrer's first name> invited you to Evergro Landscapers. Your first cut is free (unless the lawn needs a clean-up first)." and shows a short form: name, phone, email, street address and suburb, weekly or fortnightly. It shows nothing else about the referrer (POPIA). An unknown or invalid code shows the same offer without a name and no error, so a code cannot be probed.
- **Submit:** guest POST `portal.api.referral.submit_referral`, with Frappe's CSRF token, rate limited by IP (10 an hour), inputs validated, nothing personal logged. It finds a **CRM Lead** with the same phone or email and attaches to it, or creates one (source `Referral`, status New). The address, frequency and the code go in a CRM Note on the lead. It creates a `Customer Referral` (Pending) with `referrer`, `referred_name` and `crm_lead`, so the referrer sees a Pending friend. A second submit for the same lead and referrer adds nothing. With no valid code the lead is still made (the office should not lose a person), with no referral, and the page still says thanks.
- **After submit:** "Thanks! We'll be in touch soon." No email and no ToDo. Self-serve signup comes with spec 013.
- **When the lead becomes a customer:** the standard path is by hand: the office opens the **Customer Referral** (it shows the **CRM Lead**) and sets **Friend as a customer**. The status becomes Signed up and the friend turns Active after the first paid invoice with nothing overdue.
- **Data:** `Customer Referral.crm_lead` (Data, read only, the CRM Lead's name; a Data field, because the portal must install without CRM). `Evergro Portal Settings.referral_base_url` is removed and a patch deletes its stored value.
- **Checks:** unit tests for the invalid code, the duplicate lead and the rate limit; Playwright as a guest opens `/refer/<code>`, sees the first name, submits and finds the lead and the Pending referral. By hand: the page on a phone and a laptop.

### Phase 6: referrals on a Campaign with the guided sign-up (not built)

- Build the flow in Decisions 11 to 14 as one thin slice: guest API (`portal.api.promo`: `get_guest_map_config`, `get_offer_price`, `sign_up`), the screens under `features/offer/` after `OfferView.vue` (its button goes to the first step when the URL has `ref`), Vitest, Playwright `offer-referral.spec.ts`, screenshots.
- Check: backend tests for sign-up (lead name, customer name, login, Pending referral, no Subscription, rate limit, self-referral refused); by hand on `evergro.local` with a demo customer's referral code at 414 px.

## Tests

- Backend: `portal/tests/test_referrals.py`.
- Frontend unit: `frontend/src/data/useReferral.test.ts`.
- Playwright: `frontend/e2e/refer.spec.ts` and `frontend/e2e/refer-friend.spec.ts` (phase 5).
- Backend, phase 5: `portal/tests/test_refer_friend.py`.

## Out of scope

- Creating the referral from the promo flow and the automatic first-cut discount (spec 013).
- WhatsApp sharing beyond the browser's share sheet.
- A message to the referrer when a friend signs up (kind `referrals` of spec 011 has no sender yet).

## Open questions

None. Answered by the owner on 2026-12-01: a friend is Active only after paying at least one invoice and with nothing overdue now.

## Progress

- [x] Spec written (2026-12-01).
- [x] Phases 1 to 4 built together, because the thin slice is one screen over one service (2026-12-01). 23 backend tests (`test_referrals.py`), 4 Vitest tests, 3 Playwright tests and the screenshots `refer-phone-light.webp` and `refer-laptop-light.webp` pass on `evergro.local`.
- Changed from the plan: patch `fill_portal_settings_defaults` (it replaces an earlier `set_referral_defaults`), because a Single saved by code stops serving the defaults of its other fields (the dev settings read 0 and the access notes limit read empty). The invoice test captures the invoice before it is saved, because a subscription that starts in the future is pro-rated to a negative rate in tests. WebKit at 414 px was not checked: Playwright's WebKit does not install on this server (missing host libraries).
- After deploy: staff set **Standard visit item group** in Evergro Portal Settings, or no discount is applied.
- 2026-12-01: Owner answer applied (`fix/010-019-owner-answers`): `get_friend_status` needs a paid Sales Invoice before Active, and Pending until then, even when overdue. Tests and the demo seed now give active and paused friends a paid invoice.
- 2026-12-01: Phase 5 added at the owner's request (`fix/owner-review-2026-12-01`). Status line corrected: phases 1 to 4 are merged (`3ad1291`).
- 2026-12-01 (owner review 2): **Share said copied but nothing was copied.** Root cause: the dev site runs on plain http, which is not a secure context, so the browser has neither `navigator.share` nor `navigator.clipboard` (checked: `isSecureContext` false, both undefined). The code called `navigator.clipboard?.writeText(...)`, which did nothing, and reported "copied" anyway; the code's copy button had the same fault. Fix: `services/clipboard.ts` `copyText` tries the Clipboard API, then a selected hidden textarea with `document.execCommand('copy')` (works on http and older Safari), and returns whether it worked. `shareReferral` returns `failed` when no copy worked, and the screen then shows the link selected in a field with "Press and hold to copy" instead of a toast. New **WhatsApp** (`https://wa.me/?text=`) and **SMS** (`sms:?&body=`) buttons carry the message and the link. Vitest covers each path (share sheet, Clipboard API, textarea fallback, refusal, failure, both links); Playwright pastes after Share on the http dev site in Chromium and gets the link.
- 2026-12-01 **Handoff** (lane B, after merging specs 019 Phases 5 and 6 and 021 Phase 1 into `main` at `729e82f`). Next: the supervisor's item 4, "Referrals on ERPNext Campaign with the guided `/refer/<code>` flow", as a new **Phase 6** of this spec, on this branch (`feat/010-referral-campaign-flow`, cut from `main`). Nothing is built yet: write Phase 6 here first and commit it before code. What to reuse: the current friend page (`portal/www/refer.html`, `refer.py`, guest `portal.api.referral.submit_referral`, `portal.services.referral_signup`: lead dedupe, CRM Note, Pending `Customer Referral`, the 10 an hour rate limit, the POPIA rule of showing only the referrer's first name); the measuring screen (`features/account/properties/measure/MeasureView.vue` and `services/measure/`, but `portal.api.portal.get_map_config` is customer-only today, so a guest step needs a guest, rate-limited key method like spec 013 Decision 15); the price `portal.services.area_pricing.get_area_price(grass, paving)` (per m², spec 019 Phase 6; it returns no plans until staff fill the rates, so the flow needs a "we will quote you" ending); the first zone-day `route_zones.get_zone_for_point` and `get_next_open_day` (spec 021 Decision 13); the login the way spec 017 makes one (`portal.services.rollout`: Website User, role Customer, Portal User row, set-password mail). No payment step. Open points to settle in the spec, each as "assumed, confirm": ERPNext `Campaign` has only a name, description and schedules, so a fixed price, customer group or discount needs custom fields on Campaign or a `Pricing Rule` with `applicable_for: Campaign`, and spec 010 Decision 6 found Pricing Rules are not applied to subscription invoices; whether the flow is the Vue app under `/refer/<code>` (guest routes like `/promo`, spec 013) or stays Jinja; and whether the Customer and Subscription are made at sign-up or the office converts the lead (spec 013 Decision 8 makes everything in one transaction). Item 5 (screenshots and guides for the new screens) and item 6 (full backend suite, Vitest, typecheck, the refer Playwright specs) follow it. State checked at handoff: full backend suite on `test-portal.local`, Vitest 157/157 and typecheck on `main` (see the lane report for the backend result).
- 2026-12-01 **Handoff (lane B, second agent):** Phase 6 written above (Decisions 11 to 14, all "assumed, confirm"); nothing of it is built. Ready on `main`: spec 022 naming (`portal.services.naming`; a lead or customer gets the code when `address_line1` and `city` are set on the document before insert), spec 024 Campaign fields and `/offer/<slug>` (`OfferView.vue`, `portal.api.promo.get_offer`), spec 023 front image (fills the Address photo after sign-up once Google billing is on). Next agent: build Phase 6 on this branch, then squash merge.
