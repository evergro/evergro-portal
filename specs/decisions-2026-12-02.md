# Decisions of 2026-12-02

The owner was away for 16 hours and asked that every decision be made and written down, so it can be changed later. This file holds the build order for the next agents, the explanation of bundles and prices the owner asked for, what production looks like today, every decision taken for the owner, and the grill of the new specs. Production was read only (SELECT and `get_all`); nothing was changed there. No code was written in this stage.

## Build list

Build agents follow this order. One spec at a time, its phases back to back (lane rule of 2026-11-30), on `feat/025-offer-packages-and-questions` until spec 029 is done (the owner merges that branch then), and on `feat/NNN-name` branches after it.

| Order | Spec and phases | Needs | Why here |
| :--- | :--- | :--- | :--- |
| 1 | [030](030-maps-read-only-and-place-search.md) Phases 0 to 3: verified drawing visible in Desk, search on every map | Nothing | Small. Staff need it to verify drawings (028) and to draw zones (031 puts zones first) |
| 2 | [026](026-offer-conversation-and-recommendation.md) Phases 0 to 2: the conversation and the recommended package | Nothing | The flow on the open branch; the owner's most visible ask |
| 3 | [027](027-waitlist-outside-our-zones.md) Phases 0 to 3: the waitlist | 026 (the details step it reuses) | Every request gets a real Address (Decision 7), which 028 and 029 use |
| 4 | [028](028-prices-from-a-verified-property.md) Phases 0 to 3: prices from a verified property | 027 Phase 1 | The money engine: one price reader, plans from the price list, subscription from a quote |
| 5 | [029](029-offer-sign-up.md) Phases 0 to 4: sign-up, subscription, R1 card check | 028 Phases 1 and 2 | Ends the offer flow. The owner merges the 025 branch after it |
| 6 | [032](032-referral-sign-up-through-the-offer.md) Phases 0 to 2: referral sign-up | 029 | Phase 1 (the referral discount on price-list plans) is a real bug fix; it can go earlier if a lane is free |
| 7 | [031](031-staff-setup-guide.md) Phases 0 to 2: the staff setup guide | 027, 028 (the steps point at their records) | Needed before go-live; checks read the data the earlier specs make |
| 8 | [033](033-member-offers-and-birthday-month.md) Phases 0 to 3: member offers on the plan, birthday month | 028, 029 Phase 3 | Uses the first-invoice discount field |
| 9 | [034](034-zones-in-daily-use.md) Phases 0 to 3: zones in daily use | 030 Phase 2 | Re-zoning (order 17f) |
| 10 | [035](035-quote-link-page.md) Phases 0 to 3: quote link page | 028 | The owner's quote follow-up on days 1, 3, 7 |
| 11 | [036](036-installable-portal-and-push.md) Phases 0 to 2: installable portal and push | Nothing | Phase 2 may wait for the push relay credentials (open question) |
| 12 | [039](039-google-rating-on-our-pages.md) Phases 0 and 1: Google rating | Google billing (038 Phase 3) | Blocked until billing is on; build with a mocked Google meanwhile |
| 13 | [040](040-end-to-end-walk-through-and-polish.md) Phases 0 to 3: walk-through and polish | All of the above | Ends the build stage. Its Phase 0 (dev faults) can run at any time, and should run first if a lane is free: duplicate add-ons show in the offer on dev today |
| Blocked | [037](037-one-charge-on-the-billing-day.md): one charge on the billing day | A `frappe_paystack` spec | Was 016 Phase 5 |
| Blocked | [038](038-production-go-live.md): production go-live | The owner (deploy, data fixes, Google, pilot) | Agents prepare commands only |

## New spec files

`026-offer-conversation-and-recommendation.md`, `027-waitlist-outside-our-zones.md`, `028-prices-from-a-verified-property.md`, `029-offer-sign-up.md`, `030-maps-read-only-and-place-search.md`, `031-staff-setup-guide.md`, `032-referral-sign-up-through-the-offer.md`, `033-member-offers-and-birthday-month.md`, `034-zones-in-daily-use.md`, `035-quote-link-page.md`, `036-installable-portal-and-push.md`, `037-one-charge-on-the-billing-day.md`, `038-production-go-live.md`, `039-google-rating-on-our-pages.md`, `040-end-to-end-walk-through-and-polish.md`. Specs 001 to 025 moved to [`done/`](done/).

## Bundles and price list explained

You saw all four lawn items, SM, MED, LG and XL, in one bundle. That is on purpose, and here is why, in plain words.

**They are slices, not sizes.** The lawn price works like income tax brackets. Every lawn pays the first rate for its first 200 m², the second rate for the next 400 m², the third for the next 600 m², and the fourth for anything over 1,200 m². So `SVC-LAWN-SM` means "the first 200 m² of any lawn", not "a small lawn". A 700 m² lawn uses three slices: 200 m² at R0.80, 400 m² at R0.55 and 100 m² at R0.40, which is R420 a visit. A 150 m² lawn uses only the first slice. Big lawns get a lower average rate, but no lawn ever jumps in price when it crosses a line (a 601 m² lawn costs 40 cents more than a 600 m² lawn, not a whole band more).

**Why every package lists all four.** A package (a Product Bundle) lists every service it can charge. Every package mows lawns of any size, so every package lists all four lawn slices, paving, and green waste. Standard adds beds. Premium adds GreenCare (three sizes, one flat monthly price each) and the two benefits. A slice the lawn does not reach is simply not charged. Nothing is double-charged.

**Yes, there is a price list for SM to XL.** On the dev site the four lawn slices, paving, beds, hedge and GreenCare each have an **Item Price** in the standard **Standard Selling** price list (R0.80, R0.55, R0.40, R0.30 per m² a visit for lawn; R0.10 paving; R0.55 beds; R1.20 hedge; GreenCare R180, R330, R540 a month). That is the one place the money lives (spec 025 Decision 27); the settings table only holds where each slice starts and ends. To change a price, add a new Item Price with the date it starts. None of this is on production yet: production has no `SVC-…` or `PKG-…` items, no bundles and no Route Zones, because spec 019 onwards are not deployed.

**Is that price applied to anyone with a verified drawing? Not yet.** Today the price list prices only a guest's own, unchecked drawing in the offer flow. Ticking **Verified by staff** on an Address locks the drawing but prices nothing, and the office still types quotes by hand. Decided (spec 028): every verified property without a live plan gets its price from the same price list: staff press **Make quotation** on the Address and **Start subscription** on the accepted quote; a customer sees **Your price** on that property in the portal and can start it themselves. Customers who already have a plan keep their price until you decide on the move to area prices (roadmap 7.3).

**How the office quotes today (production, read 2026-12-02).** Weekly maintenance is `SRV-MAINT-WEEKLY`, priced **per visit** and quoted times 4: R200 to R300 a visit, a flat price per customer, not per m². Per-customer prices sit in price lists named after the price (`Legacy 550`, `Legacy 650`, `Legacy - 800`, `Legacy 840`, `Legacy - 850`, `Legacy 600`) and three client lists (Berg n Dal Estate, AGS Church, N3 Total Energies). The live subscriptions use 15 plans such as **Weekly Yard Maintenance - 950** (R237.50 a visit, times 4), plus **Standard Weed Control Add On** (R60 a month) on 7 subscriptions. 37 of the last 49 quotes used Standard Selling. No Pricing Rules and no Coupon Codes exist.

**What is a leftover from old tests on dev.** An early version of the seed made items that were later renamed or dropped: `SVC-POOP`, `SVC-POOL`, `SVC-CLEANUP` (still in **Offer Add-ons**, so the dev offer shows the poop scoop, pool and clean-up twice), `SVC-WEED-PAVE`, `SVC-FERT-LAWN`, `BEN-WEED-WINTER`, `BEN-FERT-SPRING`, `BEN-PRIVILEGE` and `BEN-FIFTH-WEEK`. Older test items: `Something`, `Weekly Lawn Care`, `Garden Care`, `Test Monthly Lawn Care`, `Garden Cleanup`, `Test Garden Care`, `Quote Follow-up Test Item`, `138-CMS Shoe`, and their three plans (**Weekly Maintenance**, **Monthly Garden Care R600**, **Weekly Lawn Care R800**). 18 `_Test …` items, `_Test Product Bundle Item` and the USD and NGN `_Test` price lists come from ERPNext's own test runs on the dev site. None of these exist on production, and a fresh site never makes them. You decided on 2026-11-30 that dev clutter stays; spec 040 Phase 0 only **disables** the offer leftovers that break the offer screen.

## What production looks like today (read only, 2026-12-02)

| Fact | Why it matters |
| :--- | :--- |
| No spec 019 to 025 fields or records: Address has no pin or drawing fields, there is no Route Zone, Campaign, offer item, bundle or new plan | Everything about prices, zones and offers is dev only. Spec 038 is the go-live list |
| `SRV-CLEANUP` has a Standard Selling price of **R1.00** | The offer would sell the clean-up for R1; the seed does not overwrite a price. Spec 038 Phase 2 |
| `SRV-PAVE-WEED-ADDON` has a Standard Selling price of **R0.58 per m²**, its plan costs R60 a month, and its stock UOM is Month | The add-on would show the wrong price or none. Spec 028 Decision 3 (read the stock UOM) and spec 038 |
| `SRV-MAINT-WEEKLY` has two Standard Selling prices of R237.50, one per Month and one per Visit | The old price reader took whichever came first. Spec 028 Decision 3 |
| The add-ons (poop scoop, pool skim, both, weed control) are in **Maintenance Services** with the weekly maintenance items | The referral discount must not cover add-ons. Spec 032 Decision 7, spec 038 |
| 404 CRM leads still New; 249 leads have no source; no **Waitlist** status and no **Referral** source | Spec 027 adds the status; sources are made on demand |
| CRM Lead has a custom field `custom_address` and Address has `custom_contact_html` and `custom_property_contact`, none made by the portal | Not used or changed by our specs; noted so nobody removes them |
| 0 Employee Groups, 7 active Employees, 0 Service Visits | Zones have no crew yet; visit budgets need a target rate (setup guide step 10) |
| 24 live subscriptions (11 Active, 12 Unpaid, 1 Past Due Date) for 28 enabled customers (24 Residential, 4 Commercial); all 27 subscriptions have a service address | AGENTS.md says "about 17 recurring customers"; production has 24 live. Not changed (the owner's figure), noted |
| 49 quotes: 22 Expired, 13 Ordered, 5 Lost, 5 Cancelled, 2 Open | The quote link page (spec 035) |
| 12 Module Onboardings (4 complete), no Evergro workspace | Spec 031 adds ours |
| Company phone and WhatsApp are set; the Maps key is set | Setup guide steps 2 and 3 tick on deploy |

## Decisions made for the owner

| # | Decision | Why | Where | How to change it |
| :--- | :--- | :--- | :--- | :--- |
| 1 | A spec whose remaining work moved into a new spec counts as done and moves to `specs/done/` (013, 016, 010, 021, 022, 023, 025) | One place for open work: the build list | README, each old spec's status | Move the file back and copy the phase |
| 2 | The verified price applies to every verified property without a live plan; existing plans keep their price | Self-service for new properties without undercutting or surprising today's 24 subscribers (roadmap 7.3) | 028 D1, D14 | Change D1 and D14 |
| 3 | One price reader: Standard Selling, the item's stock UOM, valid today | Production has prices in several UOMs | 028 D3 | Change `get_selling_rate` |
| 4 | Slice quantities are whole m² | Subscription Plan Detail `qty` is a whole number | 028 D7 | Use a price per 10 m², or accept rounding differences |
| 5 | The minimum call-out shows as a `CHG-CALLOUT` line at R1 a unit | Keeps money in the price list and the line visible on the invoice | 028 D8 | A per-customer Fixed Rate plan instead |
| 6 | One Subscription Plan per priced item and frequency, priced from the price list | Plans never hold money; a new Item Price changes everyone's next invoice (the 1 March increase) | 028 D9 | Fixed Rate plans per customer, as production does today |
| 7 | `Subscription.custom_quotation` stops the follow-up emails for an accepted quote | The follow-up Notification must know a quote was accepted | 028 D11 | Make a Sales Order instead |
| 8 | Staff get a ToDo to verify every new, unverified drawing | A price depends on it | 028 D13 | Drop the ToDo |
| 9 | Guests get an account and a subscription at once for a priced outcome (025 open question 5) | The goal is self-service without phoning | 029 D1 | Make sign-up end at a lead |
| 10 | The subscription starts on the zone's next open day, at least 2 days ahead, and that day of the month becomes the billing day | Keeps "subscriptions start on the billing date" (decided 2026-11-27) and removes the hand-made first invoice | 029 D6, 028 setting `first_visit_lead_days` | Change the setting, or the billing day rule |
| 11 | Rewards and deals are line discounts on the first invoice, from `Subscription Plan Detail.custom_first_invoice_discount_percent` | Pricing Rules and coupons skip subscription invoices; the subscription discount belongs to referrals | 029 D8 | Credit notes by hand |
| 12 | A once-off clean-up is a Sales Order invoiced on the first visit day | A subscription cannot hold once-off work | 029 D9 | Office invoices it by hand |
| 13 | After staff verify, a price within 10% stands; outside it the agent phones | The customer accepted a price; small drawing differences should not change it | 029 D10 | Change the 10% |
| 14 | The seeded terms no longer say "due on the 1st" | Billing days differ per customer (spec 016) | 029 D11 | Edit the Campaign terms |
| 15 | Waitlist is a CRM Lead Status, not a tag | CRM screens filter by status; one owner of the lead's state | 027 D6 | Use a tag |
| 16 | Every offer request saves the property as an Address linked to the CRM Lead | Structured data for demand by area, the map and sign-up | 027 D7 | Keep only the note |
| 17 | No terms tick for the waitlist; consent stays required | A waitlisted visitor buys nothing; POPIA needs consent | 027 D4 | Show the terms there too |
| 18 | Eight questions (round 3's ten minus beds and paving), reworded | The agreed round 3 set wins; you removed only beds and paving | 026 D5, the question table | Delete rows on the Campaign in Desk |
| 19 | The recommendation: the larger of what the drawing needs and the fullest package an answer suggests, skipping a suggestion that adds nothing for this drawing | Data only, no names in code; never recommends paying for beds nobody drew | 026 D6 | Change `get_recommendation` |
| 20 | "No VAT is added" instead of "VAT exclusive" | Evergro is not VAT registered | 026 D12 | Change the line |
| 21 | Member deals: a free add-on or a package upgrade changes the plan by itself (025 open question 9) | The ToDo-only offer was slow and easy to forget | 033 D1 to D3 | Keep the ToDo |
| 22 | Birthday 50% is a line discount on the birthday-month invoice of a Premium plan older than 6 months with no invoice over 14 days late (025 open question 8) | Neither the referral field nor a Pricing Rule works for subscription invoices | 033 D6 | Change the hook's rules |
| 23 | Referral and birthday discounts both apply | Both were promised | 033 D9 | Cap it in the hook |
| 24 | `/refer/<code>` opens the offer flow; the old form goes | One flow; links already shared keep working | 032 D1 | Keep both |
| 25 | The standard visit items for referrals are in **Maintenance Services** | Production's group for weekly maintenance; covers old and new plans | 032 D7 | Set another group in Evergro Portal Settings |
| 26 | Choosing the clean-up removes the referral's free first cut | Roadmap: "first cut is free unless the lawn needs a clean-up first" | 032 D5 | Change the referral Campaign's deal |
| 27 | Staff setup guide is Frappe's Module Onboarding on a new **Evergro** workspace; steps tick from real data | Standard; Frappe alone only ticks steps done through the guide | 031 | Edit the steps in Desk |
| 28 | Verified drawings show read only in Desk with search | Your ask; the lock stays one rule (the tick) | 030 D1 | — |
| 29 | Other zones show faint on the zone map | Avoid drawing a zone over another by accident | 030 D6 | Drop it |
| 30 | A zone change moves only untouched Upcoming visits after 7 days' notice, with an email | Your "move with notice" | 034 D4 to D6 | Change `zone_change_notice_days` |
| 31 | The quote link page is in the portal, with Frappe's Document Share Key | Your 2026-12-01 decision (AGENTS.md said `evergro_core`, corrected) | 035 D1, D2 | — |
| 32 | Optional quote lines need `Quotation Item.custom_is_optional` | ERPNext's alternative items mean "instead of" | 035 D4 | Use alternatives |
| 33 | Quotes over R5,000 need the new **Founder** role through a standard Workflow | Your rule; Workflow is standard | 035 D7 | Change `quote_approval_limit` |
| 34 | A once-off quote's deposit is 50% | A common default; no figure was given | 035 D6 | Change `quote_deposit_percent` |
| 35 | Push uses Frappe's push relay first, VAPID as the fallback | Standard first | 036 D3 | — |
| 36 | The Google rating quotes only 4 and 5 star reviews with text, but always shows the full rating | A display choice, not a filter on who is asked | 039 D5 | Show all reviews |
| 37 | No production renames (spec 022) | Your 2026-12-01 decision: built and standard names stay | 038 D3 | Phase 6 of 038 holds the plan |
| 38 | 013 Decision 7's static promo content is not revived | The steps now read the Campaign | — | — |
| 39 | Earlier assumptions kept as built: spec 019 D10 (Move pin button), D13 (4 and 2 visits), D14 (weed control per treatment); 021 D3 (polygons), D4 (Employee Group), D13 (capacity for new customers); 022 D3, D5, D6, D8, D10, D11; 023 D6, D9; 024 D10; 025 open questions 3 (Essential both frequencies), 4 (uplift 0, surcharge by staff only), 6 (item codes), 7 (benefit shown as a note) | They were built that way, nothing contradicts them, and changing them now costs more than it gives | Each spec in `done/` | Answer the spec's open question |
| 40 | The walk-through seed deletes no Route Zone or Campaign it did not make; it only disables the leftover offer items and makes the staff user `walkthrough-staff@example.com` (Sales Manager, Sales User and, since spec 028, Accounts Manager; no password: log in with a session) | Your 2026-11-30 "dev clutter stays" wins over spec 040 D4's "no Route Zone": the e2e tests need their zone, so setup guide step 1 may already be ticked on dev | 040 Phase 0, `portal/tests/walkthrough_seed.py` | Add a cleanup to the seed |
| 41 | The leftover offer items are disabled by the walk-through seed (bench execute), not by a patch | They exist only on dev; a fresh site and production never make them | 040 D5 (a) | Move `disable_leftover_offer_items` into a patch |
| 42 | The payments e2e test reads the payer details it finds and writes them back at the end, even when it fails | It restores whatever the seed or a hand check left, without the test knowing the seed's values | 040 D5 (b), `frontend/e2e/payments.spec.ts` | — |
| 43 | The read-only map in Desk has **−** and **+** zoom buttons as well as the scroll wheel | Spec 030 D1 asks for zoom; the map has no Google controls (spec 019), and staff on a phone or a trackpad need a button | 030 Phase 1, `lawn_measure.bundle.ts` | Remove the two buttons |
| 44 | A search on the Route Zone map shows the place at its own size but never closer than zoom 16 | Places Text Search often returns one building with a tiny viewport; a zone is drawn at suburb scale | 030 Phase 2, `route_zone_map.bundle.ts` `SEARCH_MAXIMUM_ZOOM` | Change the constant |
| 45 | The Desk maps (map key, zone outlines) are open to Sales User, Sales Manager and System Manager | Sales Manager is the role that writes Route Zones; before, a Sales Manager without Sales User got no map key | 030 Phase 2, `property_location.DESK_MAP_ROLES` | Edit the set |
| 46 | A refused search writes one console line per refused service (Places API (New), Geocoding API), at most two | When only Places is refused, search still works through geocoding but the key should still be fixed; one line per service names the exact API | 030 D5, `places.ts` | Log only when both are refused |
| 47 | The customer's verified map (**Your measurement**) shows the address search too; it only moves the view | Spec 030 D3 says every map has search, and D2 says a read-only search changes nothing | 030 Phase 3, `MeasureView.vue` | Put back `v-if="!isVerified"` on the search |
| 48 | `get_offer_quote` and `submit_offer_request` take an optional frequency, the visitor's **Every week instead** on the plan; a chosen frequency drops the answer's frequency reason | Spec 026 D9 asks for a re-price on the spot, and no answer can say "weekly after all" | 026 Phase 1, `offer_quote.get_quote` | Send the visitor back to the question instead |
| 49 | No `measured` list on a package; the plan lists the `measures` above 0 m² | `measures` already holds each priced area (delete before adding) | 026 Phase 1, `features/promo/plan.ts` | Add the field the spec named |
| 50 | Set frequency answers give their reason on the plan, as package and add-on answers do | The question table gives them reasons; Decision 7 only named packages and add-ons | 026 Phase 1, `get_answer_reasons` | Drop the `Set frequency` case |
| 51 | The seeded questions live in `portal/services/offer_questions.py`, not `offer_catalogue.py` | The catalogue file was 658 lines; the questions are their own concern | 026 Phase 1 | — |
| 52 | The question screenshots keep their names (`offer-question-phone`, `offer-question-desktop`) and are retaken; the plan's become `offer-plan-recommended-phone` and `-laptop`, and `offer-plan-phone` is deleted | One image per screen, no stale picture with hint lines | 026 Phase 2, the guide | Rename the files |
| 53 | A waitlist or offer property is an Address of type **Other**, with the suburb in **Address Line 2** | Address has no suburb field; Other says it is not a billing address | 027 Phase 1, `offer_property.make_property` | Change the type or the field |
| 54 | A waitlisted request moves a lead whose status is of type Open (New) to Waitlist; any other status stays | A New lead is no conversation yet, and leaving it New would hide the person from the waitlist | 027 D5, `offer_property.set_waitlist_status` | Only new leads get Waitlist |
| 55 | The details step keeps one heading for everyone, and a waitlisted pin is told only after the working-out moment | The owner wants the details first, then the news (027 D1) | 027 Phase 2, `DetailsView.vue` | Show a hint on the details step |
| 56 | **Waitlist by area** is open to Sales User, Sales Manager and System Manager; its newest request is the Address's last save; a hand-quoted lawn adds R0 to the estimate | The roles that work leads and zones; every request saves the Address; no price is invented | 027 Phase 3, `waitlist.py`, the report | Edit the report's roles, or the estimate |
| 57 | The subscription invoice reads a Based On Price List plan's rate with the portal's price reader (stock unit, valid on the period's first day); ERPNext's own rate stays when the reader finds no price | Phase 0 found ERPNext's `get_plan_rate` takes the first Item Price row of the item, with no unit and no dates, so a dated increase or a second unit could bill the wrong price. A plan whose item has no price in its stock unit is an existing customer's plan and keeps what it bills today (028 D1) | 028 Phase 2, `overrides/subscription.py` | Drop the override |
| 58 | The accepted quote is linked from the Quotation (`Quotation.custom_subscription`), not from the Subscription (`custom_quotation`) | Phase 0 found a Notification condition sees only `doc`, `nowdate` and `frappe.utils`: `frappe.db.exists` fails there, so the condition can only read the Quotation itself. One field, on the side the Notification reads | 028 D11, Phase 2, the three Notification fixtures | Add a field to the Subscription as well |
| 59 | The minimum call-out top-up is a `CHG-CALLOUT` line in whole cents: Item Price R0.01 a unit, quantity = the top-up in cents times the visits | The spec's R1 a unit gives a fraction (a R169.20 top-up), and `Subscription Plan Detail.qty` is a whole number | 028 D8, `offer_catalogue.CALL_OUT_UNIT_PRICE` | Round the top-up to whole rand and show that on the offer |
| 60 | An add-on's unit says what its price buys: stock unit **Month** is a price a month, any other unit a once-off price (the clean-up shows "R650 once-off"). The seed makes the UOM Month and moves the four monthly add-ons from Nos to Month (with their Item Prices) when they were never sold | Production already sells the weed control add-on per Month; reading the price in the item's own unit is 028 D3. An item that was sold keeps its unit, and spec 038 checks production's units | 028 Phase 1, `pricing.is_monthly`, `offer_catalogue.set_monthly_units` | Change the item's unit |
| 61 | Make customer uses Customer Group **Residential** (made when missing, spec 029 D13 planned it) and links the lead's Contact (linked to the lead, else the same email or mobile), else makes one | Leads from the offer flow have no Contact; one person must not get two | 028 D5, `lead_customer.py` | Edit `get_contact` |
| 62 | The Make quotation dialog lists only add-ons that have a price; a once-off add-on goes on the quote as "…, once-off", and Start subscription leaves it off the subscription | A quote line needs a rate; a once-off item cannot be billed every month (029 D9 owns the once-off invoice) | 028 Phases 1 and 2 | — |
| 63 | The package line's quantity on the quote is the visits a month (4 or 2) at rate 0 | A Quotation has no frequency field; the subscription reads the frequency back from the line, not from its description | 028 D6, `property_quotation.get_package_line` | Add a frequency field |
| 64 | Start subscription needs Subscription create rights (Accounts User or Accounts Manager); the walk-through staff user gets **Accounts Manager** too | ERPNext gives Sales User no rights on Subscription, and Create visits now is for Accounts Manager (spec 021) | 028 Phase 2, `walkthrough_seed.STAFF_ROLES` | Give Sales User Subscription rights with a Custom DocPerm |
| 65 | A verify ToDo goes only to drawings that can be priced: an Address linked to a Customer, or a lead's Address inside a zone; verifying closes it | A waitlisted pin (no zone) gets no price, so checking it is wasted work | 028 D13, `drawing_check.py` | Drop the zone rule |
| 66 | `Property.offer` is only on one property's page (`get_property`); the list has `null` | Pricing every property in the list costs queries for a price the list never shows | 028 D14, `properties.get_property` | Price in the list too |
| 67 | A package subscription shows the customer its package and add-on rows only, not one row per slice | A plan list of lawn slices and a call-out top-up reads like an invoice, not a plan | 028 Phase 3, `properties.get_shown_rows` | Show every row |
| 68 | Starting a subscription makes its first visits at once; a setup gap (no target rate, no crew) is logged and the daily job tries again | The customer sees the plan's visits on Schedule straight away, and staff config never blocks a sale | 028 Phase 3, `offer_subscription.make_first_visits` | Leave visits to the daily job |
| 69 | Sign-up prices the visitor's unchecked drawing through `property_quotation.get_drawing_lines`; `get_lines` (staff, a customer's own property) is the verified check plus the same function | One price path (spec 028); spec 029 D10 makes the subscription on the visitor's drawing and staff verify it after | 029 Phase 1, `property_quotation.py` | Make sign-up wait for staff to verify |
| 70 | A sign-up whose email is a login, whose email or phone is on a customer's contact, or whose lead is converted or has a customer gets the one neutral message | Without it a stranger who knows a customer's phone would join that customer's account (the lead and contact are found by phone) | 029 D3, `offer_sign_up.assert_new_person` | Match by email only |
| 71 | A logged-in person cannot sign up from an offer; they add a property in the portal | The sign-up makes a new customer and logs in as it; a customer already has Start this plan (spec 028) | 029 Phase 1, `offer_sign_up.start_subscription` | Link the new property to the session's customer |
| 72 | The new User gets the mobile number only when no other login has it; the Contact always has it | `User.mobile_no` is unique in Frappe; refusing would tell a guest the number has an account | 029 Phase 1, `offer_sign_up.make_user` | Refuse with the neutral message |
| 73 | `start_subscription` answers `redirect` and also `firstVisit`, `packageName`, `frequency`, `perMonth`, `onceOff` | The success screen shows real data without a new method (AGENTS.md: no API a phase does not name) | 029 Phase 1, `OfferSignUp` | Add a customer method that reads the subscription |
| 74 | `get_open_days` is a POST with `latitude` and `longitude`, like `check_service_area`, and returns five days | The spec's five: the first and the next four (D6) | 029 Phase 1 | Change `OPEN_DAYS` |
| 75 | A clean-up's invoice is charged by `frappe_paystack`'s overdue collection (a notice the day after the visit, the charge on a later run), not on the visit day | Its collection of the day takes only subscription invoices, and putting `subscription` on another invoice would break ERPNext's period check; changing `frappe_paystack` is out of scope | 029 Phase 0 and D9 | A `frappe_paystack` spec that collects any invoice due today with a consented card |
| 76 | First-invoice discounts on one row combine as 1 − (1 − a)(1 − b), never over 100%; a free first cut from the reward and from a deal is one free cut; a Fixed price is a percent on two-decimal rates, so it lands within a few rand | Two promises both kept, never a negative line; one free cut is what the visitor was told | 029 D8, `first_invoice_discount.get_offer_percents` | Take the larger discount instead |
| 77 | The daily once-off job invoices any submitted, unbilled Sales Order whose items are all once-off **Offer Add-ons** once its delivery date comes, also one the office made | One rule for the clean-up, whoever booked it; a marker field would be a new custom field | 029 D9, `once_off_order.get_due_orders` | Filter on the Campaign of the order |
| 78 | Sign-up makes the clean-up's Sales Order as Administrator for its insert and submit only | ERPNext's `get_item_details` checks Item read rights with no flag to skip them, and sign-up runs as Guest; every value is checked before | 029 Phase 3, `once_off_order.as_system_user` | Make the order in a background job |
| 79 | The first visit days are two columns of buttons, the first chosen | One tap, all five days seen at once on a phone | 029 Phase 2, `SignUpFields.vue` | A select |
| 80 | A verified drawing that now has no price for the signed package (a quote by hand) also makes a ToDo for the agent | The price cannot be compared, so a person must phone | 029 D10, `verified_price.check_subscription` | — |
| 81 | The referral discount reads each line at `pricing.get_billed_rate`: the portal's price reader for a price-list plan, the plan cost for Fixed and Monthly Rate, else ERPNext's first Item Price read without its permission check | It is the rate the invoice bills since spec 028 (#57); ERPNext's `get_plan_rate` checks read permission on the plan, and a guest's sign-up runs the referral sync | 032 D6, Phase 1, `pricing.get_billed_rate` | Call ERPNext's `get_plan_rate` instead |
| 82 | The patch sets `referral_item_group` only when it is empty; dev's value (Consumable, from the e2e seed) was changed by hand, and the e2e seed now moves its demo item into the set group instead of overwriting the setting | A group staff chose stays; the seed must not undo the setting on every run | 032 D7, `e2e_seed.seed_referrals` | Make the patch overwrite the group |

## Grill

A hostile reviewer's questions on the new specs, what was checked, and what changed.

| # | Question | Answer found | What changed |
| :--- | :--- | :--- | :--- |
| 1 | Does every package really charge four lawn items? | No: slices; only the part of the lawn inside each slice is charged (offer pricing code and the worked example) | Explained above |
| 2 | Can ERPNext bill a per m² price on a subscription? | Yes with a Based On Price List plan, but `Subscription Plan Detail.qty` is an Int (ERPNext JSON) | 028 D7, whole m² |
| 3 | Does the referral discount work on a price-list plan? | No: `get_standard_visit_total` multiplies `plan.cost`, which is 0 for such plans (`referrals.py`) | 032 D6 and Phase 1 |
| 4 | Does the visit budget work for a subscription with many items? | No: it needs one plan item or a set `service`, else "has no plan for the service" (`visit_budget.py`) | 028 D12 |
| 5 | Will the offer show the right add-on prices on production? | No: R1 clean-up, R0.58 per m² weed control, two UOMs for weekly maintenance (production read) | 028 D3, 038 Phase 2 |
| 6 | Do the add-ons on production sit where the referral discount would catch them? | Yes, in Maintenance Services | 032 D7, 038 |
| 7 | Does the dev offer work as seeded? | No: three leftover items show duplicate add-ons (dev read) | 040 Phase 0 |
| 8 | Do the seeded terms agree with billing days? | No: "due on the 1st" | 029 D11 |
| 9 | Does dropping the first invoice by hand break the 2026-11-27 decision? | No: it said subscriptions start on the billing date; making the first visit day the billing day keeps that and leaves no gap to invoice | 029 D6 |
| 10 | Is a tag or a status right for the waitlist? | CRM Lead Status types include On Hold (dev, CRM 1.92); CRM filters by status | 027 D6 |
| 11 | Where does a lead's property live? CRM Lead has no address fields | Standard Address with a `links` row to the CRM Lead (Dynamic Link takes any doctype); production's `custom_address` Data field is not ours | 027 D7, Phase 0 checks CRM conversion |
| 12 | Would waitlisted addresses cost Google calls? | Yes, the front image job runs on every Address save | 027 D9 |
| 13 | Can the free first cut use a Pricing Rule or a Coupon? | No: spec 010 found subscription invoices skip Pricing Rules; coupons work through them | 029 D8 |
| 14 | Does showing area prices to existing customers hurt? | Their live plans are R125 to R275 a visit (plans and legacy price lists); an area price on screen would invite comparison before you decide (roadmap 7.3) | 028 D1, D14 |
| 15 | Is the quote link page a portal job? | AGENTS.md says `evergro_core`; your later decision (2026-12-01) says the portal | 035 D1; AGENTS.md corrected |
| 16 | Do Frappe onboarding steps tick themselves from data? | No: only through the guide's own actions (Module Onboarding code) | 031 D3 |
| 17 | What happens on production with no zones? | Every visitor is waitlisted | 031 step 1, 038 Phase 4 before publishing offers |
| 18 | Can re-zoning start on production? | No pins exist there (fields not deployed) | 034 D3, 038 Phase 4 |
| 19 | Can a Notification condition check for a Subscription? | `frappe.db.exists` is in Frappe's safe globals (`safe_exec.py`) | 028 D11, Phase 0 confirms |
| 20 | Does Frappe v15 have guest share links and push? | Yes: `Document Share Key` and `frappe/push_notification.py` (relay) | 035 D2, 036 D3 |
| 21 | Is "VAT exclusive" right? | Not for a business that is not VAT registered | 026 D12 |
| 22 | Do the seeds need groups dev lacks? | Dev has no **Residential** customer group and no **Maintenance Services** item group | 029 D13, 032 D7 make them when missing |
| 23 | Are fewer questions better? | Probably, but round 3's set was agreed | 026 D5 keeps eight |
| 24 | Does making a Customer to quote a lead clutter the customer list? | Yes for leads who never buy; ERPNext's Quotation cannot take a CRM Lead. Accepted; staff can disable a customer who never buys | 028 D5 (assumed) |
| 25 | Does spec 025's item table match the seed? | No: `SVC-FERT-LAWN`, `CHG-CALLOUT` and `CHG-COMPLEX` are listed but not seeded; `BEN-BIRTHDAY` and `BEN-LOYALTY-LABOUR` are seeded but not listed | Note in 025 Progress; `CHG-CALLOUT` is seeded by 028 |
| 26 | Does the owner's "about 17 recurring customers" hold? | Production has 24 live subscriptions | Noted above, AGENTS.md not changed |
| 27 | Is every new field explained against standard ones? | Five new custom fields (`Subscription.custom_quotation`, `Subscription Plan Detail.custom_first_invoice_discount_percent`, `Quotation Item.custom_is_optional`, `Company.custom_google_place_id`, and the `Push` channel option) and four settings; each spec's Doctypes table names the standard ones considered | `data-model.md` lists them as planned |
| 28 | Does each phase have an automatic and a hand check? | Yes, after adding Phase 0 to every spec (the README rule) | All specs |

## Specs housekeeping

- Moved to `specs/done/` with `git mv`: 001 to 025. Links fixed in `specs/README.md`, `docs/introduction/what-is-the-portal.md`, `docs/introduction/how-it-works.md`, `docs/reference/api.md`, `docs/guides/follow-up-open-quotes.md`, and the tree in `ARCHITECTURE.md`.
- Each moved spec with open work says where it continues: 010 → 032, 013 → 029, 016 → 037, 021 → 034, 022 → 038, 023 → 038, 025 → 026, 027, 029, 033.
- `_template.md` gained **Doctypes**, **Data** and **Open questions** sections, as the global rules and the owner ask.
