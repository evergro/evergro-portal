# Referral sign-up through the offer flow

Date: 2026-12-02
Status: **Done** (2026-12-02, Phases 0 to 2). Replaces spec 010 Phase 6 (the plan on branch `feat/010-referral-campaign-flow`, never built). Needs spec 029.

## Problem

A friend who opens `/refer/<code>` fills a short form and becomes a lead; the office does the rest by hand (spec 010 Phase 5). The owner wants the referral link to give the same guided, step-by-step sign-up as an offer, with the friend's own price (roadmap, 2026-12-01 afternoon). The referral discount also reads `Subscription Plan.cost`, which is 0 for a plan priced from the price list, so a friend's referrer on a sliced plan (spec 028) would get no discount.

## Goal

A friend opens a customer's referral link, sees "{first name} invited you" on the referral offer, goes through the same steps as any offer and signs up; the referrer sees the friend as Pending at once and gets their discount when the friend is active. The referrer's discount is right for every kind of plan.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One flow | `/refer/<code>` redirects (server side, 302) to `/offer/<slug of the referral Campaign>?ref=<code>`. The referral Campaign is the running Campaign with reward type **Referral discount** and audience New clients; if several, the one with the latest start date; if none, `/offer/standard?ref=<code>`. The Jinja form page `refer.html` and `submit_referral` are removed (delete before adding); the route stays so every link already shared keeps working |
| 2 | The code in the flow | `usePromoFlow` keeps `ref` in its state. The offer page shows "{first name} invited you" above the headline for a valid code (only the first name, spec 010 POPIA rule). An unknown code shows the offer with no name and no error, so a code cannot be probed |
| 3 | What sign-up adds | `start_subscription` (spec 029) with a valid `ref` makes a `Customer Referral` (Pending → Signed up at once, because the friend is now a Customer) with `referrer`, `referred_name`, `referred_customer`, `crm_lead` when one was reused, and `campaign` (spec 010 Decision 11), so the Campaign's percent and cap apply. A quote or waitlist outcome makes a Pending referral with `crm_lead`, as the old form did |
| 4 | Self-referral and abuse | Refused when the friend's phone or email is the referrer's; one referral per friend (`referred_customer` unique); the sign-up rate limit of spec 029 applies |
| 5 | The friend's reward | The referral Campaign's reward applies on the first invoice like any offer's (spec 029 Decision 8). The roadmap's "first cut is free unless a clean-up is needed": the referral Campaign is seeded with reward **Free first cut**, and choosing the clean-up add-on (the `lastcut` answer "Longer than that") removes the free first cut for that sign-up, with a line on the plan saying so |
| 6 | The referrer's discount on every plan | `referrals.get_standard_visit_total` uses `get_plan_rate(plan, qty, customer)` (the rate ERPNext bills, as the visit budget does) instead of `plan.cost`, so a Based On Price List plan counts. It still counts only lines whose item is in `referral_item_group` |
| 7 | Which items are the standard visit | The lawn slice items, `SVC-PAVE` and `MAT-WASTE` (mow, edge, blow, green waste) move to item group **Maintenance Services**, production's group for the weekly yard maintenance items (dev has no such group: the patch makes it when missing), by a patch only while they are still in `Services`. `referral_item_group` is then **Maintenance Services** on every site. Beds, GreenCare and add-ons stay out, so they are never discounted (spec 010 offer). Production's add-ons in Maintenance Services move to `Offer Add-ons` (spec 025 production step, repeated in spec 038) |
| 8 | Seed | Patch `seed_referral_campaign`: a Campaign **Refer a friend** (reward Referral discount, percent 10, cap 100 from the settings' current values, Free first cut as its deal, the standard questions), only when no Referral discount Campaign exists |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Campaign`, `Campaign Deal`, `Campaign Question` | Standard and ours | The referral Campaign and its reward | New **record** **Refer a friend** |
| `Customer Referral` | Ours (spec 010) | The friend, with `campaign` and `crm_lead` | None |
| `Customer` | Standard | `custom_referral_code` (spec 010) finds the referrer | None |
| `Subscription`, `Subscription Plan` | Standard | The referrer's discount (`additional_discount_amount`, owned by the referral sync) | None |
| `Item`, `Item Group` | Standard | The standard visit items in **Maintenance Services** | None (records move group) |
| `CRM Lead` | Standard | Reused or made for quote and waitlist outcomes | None |

## Data

No new field. Patches `move_standard_visit_items` and `seed_referral_campaign`, and `referral_item_group` set to Maintenance Services when empty. Removed: `portal/www/refer.html` form and `portal.api.referral.submit_referral`, their tests and `e2e/refer-friend.spec.ts` (replaced). API: `get_offer` takes an optional `ref` and returns `invitedBy` (first name or null).

## Phases

### Phase 0: facts

- On `evergro.local`: every place that links to `/refer/<code>` (Refer a friend screen, share text, emails); the referral Campaign on dev (none was made yet, spec 025 Progress); what `get_plan_rate` returns for a Based On Price List plan and for production's Fixed Rate plans.

### Phase 1: the referrer's discount on every plan

- Build: Decision 6 and 7 with their patch.
- Check automatically: a sliced weekly subscription with one active friend gets 10% of its lawn and paving lines and nothing on beds, GreenCare or add-ons (fails on the old `plan.cost` code); a Fixed Rate plan gives the same as before; the patch twice moves each item once and leaves an item staff moved.
- Check by hand: run the sync on the demo referrer and read the next invoice's discount.

### Phase 2: the link opens the offer flow and sign-up records the friend

- Build: the redirect, the referral Campaign seed, `invitedBy`, `ref` in the flow state, Decisions 3 to 5 in `start_subscription` and in the lead outcomes; remove the old form.
- Check automatically: backend: valid code redirects with `ref`, unknown code redirects without a name, no referral Campaign falls back to standard; sign-up with `ref` makes a Signed up referral with the campaign; self-referral is refused; the clean-up answer removes the free first cut; the referrer's Refer screen lists the friend. Playwright: a guest opens a demo customer's link at 414 px, sees the first name, signs up (Paystack mocked) and the referrer sees the friend.
- Check by hand: share from the Refer a friend screen on a phone and follow the link; screenshots `refer-offer-phone-light.webp`; update `docs/guides/refer-a-friend.md`.

## Tests

`portal/tests/test_referrals.py` (plan rate), `test_referral_sign_up.py`; Playwright `offer-referral.spec.ts`.

## Out of scope

- A message to the referrer when a friend joins (kind `referrals` of spec 011 has no sender yet; a WhatsApp template first, roadmap 17e).
- Referral rewards in cash.

## Open questions

None blocking. Assumed: Decisions 1 (the old form goes), 5 (clean-up removes the free cut, from the roadmap wording) and 7 (Maintenance Services is the standard visit group).

## Progress

- 2026-12-02: Spec written. Spec 010 Phase 6's plan (branch `feat/010-referral-campaign-flow`) is replaced: its Decisions 11 to 14 are kept where they fit (reward on the Campaign, discount stays on the subscription, POPIA and anti-abuse rules); its "no Subscription at sign-up" is replaced by spec 029.
- 2026-12-02: **Phase 0 done (facts on `evergro.local`).** (1) Links to `/refer/<code>`: only `referrals.get_referral` builds it (`<site URL>/refer/<code>`), and the Refer a Friend screen (`useReferral`: Share, WhatsApp, SMS, copy) shares that URL; no email or notification template links it; `www/refer.html` and the e2e `refer-friend.spec.ts` and `docs-screenshots-owner-review.spec.ts` open it. (2) No Campaign has reward type **Referral discount** on dev (Spring special has reward Free first cut, with an unused referral percent 10). (3) `referral_item_group` on dev was **Consumable**, set by `e2e_seed.seed_referrals` from its demo item's group; dev had no **Maintenance Services** group and the six standard visit items were in **Services**. (4) ERPNext `get_plan_rate(plan, 1)`: a Based On Price List plan returns the first Item Price (lawn slices R0.80 to R0.30, paving R0.10, package items 0), a Fixed Rate plan its `cost` (R600, R800). It also checks read permission on the plan, which a guest's sign-up would fail (the referral's `on_update` runs the sync). Every price-list plan has `cost` 0, so the old code gave a sliced subscription no discount. Production was not read (no SSH permission for this agent); its plans are Fixed Rate per the 2026-12-02 morning read.
- 2026-12-02: **Phase 1 done.** `pricing.get_billed_rate(plan, qty, customer, on_date)`: the portal's price reader for a price-list plan (what `overrides/subscription.py` bills, decisions #57), the plan's `cost` for Fixed and Monthly Rate, else ERPNext's first Item Price without its permission check. `referrals.get_standard_visit_total` uses it on the subscription's current period start. `offer_catalogue.move_standard_visit_items` (patch `move_standard_visit_items`) makes **Maintenance Services** under Services when missing, moves the four lawn slices, `SVC-PAVE` and `MAT-WASTE` there only while they are in **Services**, and sets `referral_item_group` when empty; a fresh site's seed makes those items in Maintenance Services at once. `e2e_seed.seed_referrals` now puts its demo plan's item in the group set in the settings instead of overwriting the setting. Tests (`test_referrals.py`, 30 pass on `test-portal.local`): a sliced subscription (1,200 m² lawn, 400 m² paving, 800 m² beds) gets R100, 10% of the lawn and paving only; it failed with 0 on the old `plan.cost` code before the fix; the Fixed Rate tests still give R80; the patch twice moves each item once and leaves an item staff moved and a group staff chose. `test_offer_pricing`, `test_property_quotation`, `test_visit_budget` pass. By hand on `evergro.local`: dev's group set to Maintenance Services, `seed_referrals` and the sync on the demo referrer: 10% with one active friend, R80 on the R800 Fixed Rate plan as before; the price-list subscription ACC-SUB-2026-00030 counts R1,678.40 of standard visit (its lawn slices; the package line at R0 and the poop scoop add-on are not counted). Changed from the plan: the spec named ERPNext's `get_plan_rate`; the portal's reader comes first because that is what the invoice bills since spec 028, and ERPNext's read is used without its permission check (decisions #81).
- 2026-12-02: **Phase 2 done.** `/refer/<code>` (`www/refer.py`) answers 302 to `/offer/<slug>?ref=<code>` of the running Referral discount Campaign for new clients with the latest start date, else `/offer/standard?ref=<code>`; `refer.html` is a one-line comment (Frappe needs a template for the route) and `portal.api.referral.submit_referral`, `referral_signup.submit_referral`, `test_refer_friend.py` and `e2e/refer-friend.spec.ts` are removed. `get_offer(slug, ref)` returns `invitedBy` (first name or null); `OfferView` shows "{name} invited you" above the headline; the router keeps `?ref` in the flow state (`usePromoFlow.state.ref`, kept by `reset`, cleared on another campaign) and the details step sends it as `selection.ref`. `start_subscription` makes a Signed up **Customer Referral** with `crm_lead` and `campaign`, completes a Pending one the lead already had, and refuses the referrer's own email or phone with the neutral message; `submit_request` (quote and waitlist) makes a Pending referral as the old form did. Patch `seed_referral_campaign` made **Refer a friend** on dev (percent 10, cap 100, deal **Your first cut is free**, the standard questions, referral terms before the general terms); its offer page shows **First cut free**. The quote marks a referral Campaign's free first cut deal `isLostWithCleanUp`: the plan strikes it through with "Your first cut is not free because you chose a clean-up first", and sign-up drops it when a once-off add-on is chosen. Tests: `test_referral_sign_up.py` (16: redirect for a valid, unknown and no-campaign code, the first name only, sign-up with the referral and its campaign, unknown code, self-referral refused, a pending referral completed, the free cut lost with a clean-up and kept on another campaign, waitlist referral, self-referral request keeps the lead without a referral, the seed once); `test_offer_sign_up`, `test_offer_api`, `test_offer_waitlist`, `test_offers`, `test_first_invoice_discount`, `test_referrals`, `test_routing`, `test_api_guard`, `test_waitlist_report` pass on `test-portal.local`; Vitest 198 pass (new `isDealLost`), typecheck clean; Playwright `offer-referral.spec.ts` (2 pass: an unknown code shows no name; a friend at 414 px opens the demo customer's link, sees "E2E invited you", signs up to the card page, the referral is Signed up on Refer a friend, and the referrer, logged in with a session, sees the friend as Not started) and the offer suites `offer-sign-up`, `offer`, `offer-flow`, `offer-waitlist` (58 pass, one worker). By hand on `evergro.local` in Chromium at 414 and 1280 px, light and dark: the offer page with the name, the plan with the clean-up chosen. The seeded offer text was shortened after the phone check, because the three-line clamp cut off "unless the lawn needs a clean-up". Screenshots `refer-offer-phone-light/-dark.webp`, `refer-offer-clean-up-phone-light/-dark.webp` (the offer pages are always brand green, so dark matches light); guides `refer-a-friend.md`, `where-to-find-it.md`, `reference/api.md`, AGENTS.md route row. Decisions #83 to #89. Not done: the iPhone check in Safari (owner: open `/refer/<a customer's code>?v=32` on the iPhone; WebKit does not start on this server). Changed from the plan: the Paystack window is not mocked in the e2e test, which stops at the card page (spec 029's test covers the card check); old screenshots `refer-friend-*.webp` deleted with the page.
