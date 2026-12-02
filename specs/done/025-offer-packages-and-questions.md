# Offer packages, questions and sliced pricing

Date: 2026-12-01
Status: **Done.** Written first, then built as thin phases. It makes spec 013 real: the `/offer/<campaign>` steps stop using mock data. **Done 2026-12-02: Phases 1 to 5 and the price list phase. Phase 6 moved to [spec 029](../029-offer-sign-up.md); open questions 5, 8 and 9 decided in [the decisions of 2026-12-02](../decisions-2026-12-02.md); the questions rewritten by [spec 026](../026-offer-conversation-and-recommendation.md); the waitlist by [spec 027](../027-waitlist-outside-our-zones.md).**

## Problem

The steps after `/offer/<campaign>` read mock data (`promoApi.ts`): a fixed price ladder, three house layouts and guide questions in code. Production runs without mocks, so the offer page can only open WhatsApp. Prices cannot follow a measured lawn, every campaign would ask the same questions, and nothing records which package a visitor chose.

## Goal

A guest opens `/offer/<campaign>`, gives an address, answers that campaign's own questions, draws the lawn (and paving and beds when they matter) on the map, and sees three packages priced from the real rates, with the add-ons and upsells that fit their answers and the campaign's deals. A property outside every Route Zone lands on the waitlist, a size nobody has a price for lands on a quote request. Staff change rates, packages, questions and deals in Desk, never in code.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One flow | `/offer/<campaign>` with real data (owner, 2026-12-01). The standard `Campaign` (spec 024), per m² pricing and `Route Zone` (spec 021, the zone comes from the pin). The mockup steps are reused. No `Promo Campaign`, `Service Area` or `Service Bundle` doctype (this replaces Decisions 2 to 5 of spec 013) |
| 2 | Sliced rates | A rate applies to the part of the area inside its slice, like tax brackets. 700 m² of lawn is 200 m² at the first rate, 400 m² at the second and 100 m² at the third. Rates are rows, never code |
| 3 | Where the rates live | Child table `Area Rate Slice` on `Evergro Portal Settings` (`area_rates`). One row: `item`, `measure` (Lawn, Paving, Garden beds, Hedge), `from_area`, `to_area` (0 = no limit), `rate` and `is_flat_monthly_price`. The lawn slices point at `SVC-LAWN-SM`, `-MED`, `-LG`, `-XL`; GreenCare rows are flat monthly prices for a lawn size. No standard doctype holds a slice: `Item Price` has one rate for one item and `Pricing Rule` slabs price a whole quantity at the slab's rate, not the part inside it |
| 4 | Extend, do not duplicate | `pricing_method` (spec 019) gets a third value, `Sliced per m²`, which becomes the default. The old single rate settings stay for `Per m²`. The call-out minimum is the existing `weekly_minimum_per_visit` and `fortnightly_minimum_per_visit` (R250). `area_pricing.py` gets the slice maths; one place prices a lawn |
| 5 | Items | Standard `Item` records with the owner's codes (table below), in item group `Services`, unit `Square Meter` where the price is per m². Seeded by a patch that is safe to run twice. Only what does not exist is created |
| 6 | Packages | A standard `Product Bundle` for each package: parent item `PKG-ESSENTIAL`, `PKG-STANDARD`, `PKG-PREMIUM`, children are the service items. An included item with a rate row is charged; an included item with no rate (the winter weed control and spring fertiliser benefit) is included free and listed |
| 7 | Frequencies | Weekly (4 visits a month) and Fortnightly (2), from `area_pricing.VISITS_PER_MONTH` (spec 019 Decision 13). Fortnightly uses the weekly per-visit price times `1 + fortnightly_uplift_percent / 100`, a new setting that is 0 until the owner decides |
| 8 | Add-ons and upsells | Add-ons are the items in item group `Offer Add-ons` (a record, so staff add one). Add-on prices are per month, as on production: an `Item Price` on `Standard Selling` (poop scoop R250, pool skim R250, both R400, pavement weed control R60, clean-up R650 once-off, read from production on 2026-12-02). An add-on with no price shows "We confirm the price" (hedge trim). Upsells are worked out, not stored: GreenCare when the package lacks it, and weekly when the visitor chose fortnightly |
| 9 | Measures | Beds join grass and paving as a third shape type on the measure screen (`beds`, `Address.custom_beds_area`). Hedge is not measured online: it is an add-on priced per m² and confirmed by the office. The server works every area out from the shapes, never from the browser's number |
| 10 | Questions are the campaign's own | Child table `Campaign Question` on `Campaign` (`custom_questions`). One row for each answer: the question's key, text and "why we ask", the answer's key, label and hint, and its effect. Frappe has no nested child tables, so the question's text repeats on its answer rows; staff edit a question by editing its rows |
| 11 | Effect of an answer | `effect` is one of: `Suggest package` (an item), `Add add-on` (an item), `Set frequency` (Weekly or Fortnightly), `Ask to measure` (grass, paving or beds) or `Nothing`. The effect is data; the engine has no campaign names |
| 12 | Deals | Child table `Campaign Deal` on `Campaign` (`custom_deals`): `deal_type` (Free first cut, Percent off first month, Free add-on, Coupon Code), `label`, `value`, `item`, `coupon_code` (Link Coupon Code), `package` (optional, the deal applies to that package only) and `requires_answer` (`question:answer`, optional). The existing reward fields (spec 024) stay the headline reward on the offer page; deal rows are the extra, answer-driven ones. Applying a deal to an invoice belongs to the subscription phase (013 Phase 6) |
| 13 | Guests | New guest methods in `portal.api.promo`: `get_offer_flow`, `get_offer_quote`, `check_service_area`, `submit_offer_request`. Each is rate limited, reads nothing private and answers an unknown or ended campaign like spec 024 |
| 14 | Final step | The guest ends with a **CRM Lead** carrying the chosen package, frequency, add-ons, areas and price in a note (the lead path of spec 010 Phase 5, same consent wording), or on the waitlist or quote list. Creating the account, subscription and the R1 card check is Phase 6 and waits for the owner (Open question 5) |
| 15 | First login | The Home checklist (spec 005 Phase 4) grows into a dismissible guide: profile, property pin and lawn, card, billing day, notification settings. A close button hides it. The choice is a standard per user default (`frappe.defaults`), so it follows the person to another device and needs no custom field |
| 20 | Offer address is a secret token (owner, 2026-12-02) | A Campaign's public slug is a random 40 character token (`secrets.token_hex(20)`), generated once when the Campaign is saved without one, unique and editable. The Campaign keeps its readable name in Desk. There is no default campaign: `/promo` and `/start/*` with no offer go to `/`. An unknown slug shows the same "offer has ended" page as an ended one. The patch `replace_guessable_offer_slugs` replaces `spring-special`. Never logged |
| 17 | Birthday month (owner, 2026-12-01 and 2026-12-02) | Premium gives 50% off the fee of the customer's birthday month, after 6 consecutive months of active service (decided; the notes said 12 months). The sign-up asks for the birthday, optional, with a line saying why and that it is kept only for this (POPIA). It is stored on the `User` (`birth_date`, which exists and spec 007 edits), never on the lead note in full: the note keeps day and month only |
| 18 | Garden beds on the map (owner, 2026-12-01) | Built in Phase 3: `beds` shape on the measure screen, `Address.custom_beds_area` (read only, worked out from the shapes), locked with the other areas once staff tick **Verified by staff** (spec 019). Standard and Premium use it |
| 19 | Questions and their options | The owner asked for a child table of questions with a child table of options. Frappe cannot nest a child table in a child table, so one table holds one row for each option and rows with the same question key form a question. Staff add as many questions and options as they like in Desk |
| 21 | The ended-offer page (owner, 2026-12-02) | An unknown, inactive or expired address shows a page as good as the offer page: brand, heading, a short friendly text, the support phone and WhatsApp, and the button **Get your price without the offer**. The button opens the same flow at `/offer/standard/address` with no deal. `standard` is a reserved address that maps to a seeded Campaign named **Standard prices**: the same questions, no deals, no reward and no coupon (a campaign, not a campaign-less path, so questions stay configuration). The page does not say whether the address ever existed |
| 22 | Audience (owner, 2026-12-02) | `Campaign.custom_audience` (Select, New clients or Existing clients, default New clients). New clients: the public flow. Existing clients: a popup on Home (frappe-ui `Dialog`) for logged-in customers, shown once for each customer and campaign, never a card, banner or menu item. The choice (`accepted` or `dismissed`) is a per user default `portal_member_offer_<campaign>`, the same mechanism as the first-login guide (a scrubbed key, or Frappe reads it as a user permission). It shows only inside the campaign's dates, only to a customer with **Promotions** switched on in their notification settings (strict: promotions default to off), and never while the guide is open. Answering is refused unless that offer is the one being shown to that person now (ownership). A guest at `/offer/<slug>` of an existing-clients campaign sees only "Log in to see this offer" |
| 23 | Accepting a member offer | Records the choice and makes a ToDo for the **Quote follow-up agent** to add the deal to the customer's plan by hand. Adding a plan line to the Subscription automatically needs the owner's choice of which plan item each deal means (Open question 9) |
| 24 | Terms (owner, 2026-12-02) | `Campaign.custom_terms` (Text Editor, **Terms**). The offer page shows a **Terms** link that opens them in a sheet (cleaned on the server with an allow-list of headings, paragraphs, lists, bold, italic and safe links; the page itself never scrolls). The details step asks for a required **I accept the terms** tick. The request sends the terms version (a 16 character SHA-256 of the cleaned text) and the server refuses an old or missing one. Every acceptance adds a CRM Note **Terms accepted: <version>** on the lead with the date and the full wording, so an earlier acceptance is never overwritten (spec 013 had only the consent line in the note). The ended page shows no terms. The Spring special has **draft terms for lawyer review (build order item 17g)** seeded by a patch, only while its terms are empty |
| 25 | Round 3 (owner, 2026-12-02) | **Terms and conditions** is the label of the link, sheet and tick. The offer page uses one spacing scale (8, 16, 32, 48): pill, headline, reward and text 16 apart, the button 32 below, the info line 8 below it, centred. A hero image is shown clean, with the three packages as chips; the packages panel is only the fallback. The header has the **Support** menu (Call us, WhatsApp us) from `usePublicSupport`, as on the portal's Support tab. One finished wave band at the foot of the page, in the flow and never behind text. **Ended, future, draft and unknown addresses redirect to `/offer/standard`** (`www/portal/index.py` on the server, the router on the client), a real Campaign **Standard prices** with its own headline, text, hero image and draft terms, no reward, no dates, no deals. The address step asks City and a 4 digit Postal code (required, validated on the server). One shared `promo-page` class on `html` (brand colour, dark colour scheme) fixes the white strip on every bare promo page, and `/refer` has the same in its template. The questions became a conversation: ten discovery questions, one a screen, a line before, a reply after each answer, a slim progress bar with no counter, and on a desktop a picture or three promises beside them. New Campaign Question fields `lead_in`, `image`, `answer_reply` and `reason`; the plan step lists the reasons ("You have a dog, so we added...") |
| 26 | Round 4 (owner, 2026-12-02) | **No scroll:** every offer step that does not really need length is `h-dvh` with the page never scrolling; long steps (plan, details) scroll only in their own area (`.promo-scroll`). **White strip:** could not be reproduced in Chromium with visible scrollbars on any dark promo page (screenshots read at the right edge); hardened at the first paint (inline critical CSS and class in `www/portal/index.html`), `html.promo-page` and its body take the brand colour, dark colour scheme, scrollbar colours, no scrollbar gutter, and an e2e pixel check at the right edge. **Landing:** no packages; no hero image shows a mowing-stripe brand panel. **Reward type:** Customer group removed (patch clears it and deletes its field); Discount %, Fixed price, Free first cut and Referral discount all have labels; the value shows for Discount % and Fixed price. **Verified lock:** `lawn_shapes.assert_measure_unlocked` first in Address validate refuses a change of shapes or any area while the saved Address is verified, for staff and customer; Desk shows the fields read only and no map. **Measure tool:** mouse clicks add points and Move pin means click the new place; touch has the crosshair, hidden while the pin is placed, with the pin at the map centre; dotted preview line and dotted closing hint (`isCrosshairShown` in the editor state). **Support menu** is above everything and closes on outside click and Escape. **One shell** (`StepShell`, `JourneyProgress`) with one progress bar for address, questions, measure, plan, details and done; `feedback.ts` holds the timings (700 ms Got it, 1300 ms reply, 800 ms minimum loading); reduced motion switches animation off in CSS. **Quote follow-up** goes to the Quotation's open assignee, else its owner, else the setting. **Referrals:** Settings stay the default; `Customer Referral.campaign` lets a Referral discount Campaign override percent and cap for friends who joined through it |
| 27 | Money in the Price List (owner, 2026-12-02) | Each slice is an Item and its rate is the **Item Price** of that Item in `Standard Selling` (the list the add-ons already use) valid today, newest `valid_from` first. `Area Rate Slice` keeps only the limits (`item`, `measure`, `from_area`, `to_area`) and `is_flat_monthly_price`; its `rate` field is gone, so there is one place for money. A dated increase is a new Item Price (the old one ends the day before). A slice with no valid price makes its package a quote. Slices stay marginal. The plan's `lines` are one for each slice item with its m² quantity, rate and amount (an invoice can show them), and `measures` keeps the total of each area. The minimum per visit and the complexity and fortnightly settings stay. The patch `move_slice_rates_to_item_prices` first makes the price list, copies rates typed in the old column to Item Prices, then fills the rest from the notes' rates, and never overwrites an Item Price that exists. The `Sliced per m²` method keeps its name: the slice maths is the same and only where the rate comes from changed |
| 16 | Complexity surcharge | The 10% complexity surcharge (`CHG-COMPLEX`) is a staff decision after a visit. It is not shown to a guest and not built here (Open question 4) |

### Items

| Code | Name | Unit | Used by |
| :--- | :--- | :--- | :--- |
| `SVC-LAWN-SM` | Lawn mowing, first 200 m² | Square Meter | Essential, Standard, Premium (slice 0 to 200, R0.80) |
| `SVC-LAWN-MED` | Lawn mowing, 200 to 600 m² | Square Meter | all packages (R0.55) |
| `SVC-LAWN-LG` | Lawn mowing, 600 to 1,200 m² | Square Meter | all packages (R0.40) |
| `SVC-LAWN-XL` | Lawn mowing, over 1,200 m² | Square Meter | all packages (R0.30) |
| `SVC-PAVE` | Hard surface blowing | Square Meter | all packages (R0.10) |
| `SVC-BEDS` | Garden bed turning and weeding | Square Meter | Standard, Premium (R0.55); add-on "extra beds" |
| `SVC-EDGE` | Hedge and brush trim | Square Meter | add-on (R1.20, per m², confirmed by the office) |
| `MAT-WASTE` | Green waste up to 200 kg a visit | Nos | all packages, included, no rate |
| `SVC-GREENCARE-SM`, `-MED`, `-LG` | GreenCare monthly: fertiliser and aeration | Nos | Premium; upsell on Essential and Standard (R180, R330, R540 a month for 0 to 200, 200 to 600, 600 to 1,200 m²; over 1,200 m² is quoted) |
| `SRV-PAVE-WEED` | Pavement Weed Control (production item, R3.22 per m² once-off) | Nos | Premium benefit, free in winter after 6 months; also offered once-off |
| `SRV-PAVE-WEED-ADDON` | Pavement weed control, monthly add-on (production, R60 a month) | Nos | add-on |
| `SVC-FERT-LAWN` | Spring lawn fertilisation | Nos | Premium benefit, free after 6 months (SLA) |
| `SRV-POOP-SCOOP-ADDON` | Weekly Dog Poop Scoop - Monthly Add-On (production, R250 a month) | Nos | add-on |
| `SRV-POOL-SKIM-ADDON` | Weekly Pool Surface Skim - Monthly Add-On (production, R250 a month) | Nos | add-on |
| `SRV-BUNDLE-POOP-POOL-ADDON` | Poop scoop and pool skim together (production, R400 a month) | Nos | add-on |
| `SRV-CLEANUP` | Standard Yard Clean Up (production, R650 once-off) | Nos | add-on |
| `CHG-CALLOUT` | Minimum call-out | Nos | the R250 minimum per visit (stored in the settings) |
| `CHG-COMPLEX` | Complexity surcharge, 10% | Nos | staff only |
| `PKG-ESSENTIAL`, `PKG-STANDARD`, `PKG-PREMIUM` | The three packages | Nos | the Product Bundle parents |

The notes' `SVC-LAWN-*` codes were flat size bands; they now name the four slices. `SVC-EDGE` is the notes' code for hedge trim. The `SVC-GREENCARE-*`, `SRV-PAVE-WEED`, `SVC-FERT-LAWN`, `SRV-POOP-SCOOP-ADDON`, `SRV-POOL-SKIM-ADDON`, `SRV-CLEANUP` and `PKG-*` codes are new, chosen to match the pattern. Confirm.

### Packages

| Package | Contains | Needs measured | Weekly (4 visits) | Fortnightly (2 visits) |
| :--- | :--- | :--- | :--- | :--- |
| Essential | mow, edge, hard surface blowing, green waste up to 200 kg a visit | grass, paving | yes | yes |
| Standard | Essential, garden bed turning, and weed control of the beds | grass, paving, beds | yes | yes |
| Premium | Standard, GreenCare (fertiliser and aeration), and two benefits (owner, 2026-12-02): 50% off the fee of the customer's birthday month after 6 consecutive months of active service, and free labour for over-seeding, lawn dressing and mulching when the customer buys the materials from Evergro |

Not included now (the owner's first list, dropped on 2026-12-02): free winter pavement weed control and free spring lawn fertilising (SLA, after 6 months), gravel top-up labour, Evergro Group Privilege (priority, no call-out fees) and the free fifth week of a five-week month. They may return later.

Add-ons: poop scoop, pool, hedge trim, extra beds, once-off clean-up. Upsells: GreenCare on Essential and Standard, and fortnightly to weekly.

## Data

New doctypes: child `Area Rate Slice` (on the settings), child `Campaign Question` and child `Campaign Deal` (on Campaign). No new normal doctype. New fields: `Evergro Portal Settings.area_rates` (Table), `fortnightly_uplift_percent` (Percent, 0); `Address.custom_beds_area` (Float, read only); `Campaign.custom_questions`, `custom_deals` (Tables) in a section **Questions and deals**. Records: the items, three Product Bundles, item group `Offer Add-ons`, the slices and the Spring special's questions and deal, all by one idempotent patch. All of it goes into `data-model.md`.

### Price formula

1. Per visit for a package = the sum, over its charged items, of the amount for that item's measured area; then not less than the minimum call-out for the frequency.
2. An item's amount = the sum over its measure's slices of `rate` x the part of the area inside the slice (`min(area, to_area) - from_area` when above `from_area`). Lawn slices are tied to the lawn only, paving and beds have one slice each.
3. Per visit, fortnightly = per visit, weekly x `(1 + fortnightly_uplift_percent / 100)`.
4. Per month = per visit x visits a month + the package's flat monthly items (GreenCare for the lawn size).
5. A priced add-on adds its `Item Price` per month (the clean-up once). Nothing is added for an unpriced one.
6. Prices are VAT-exclusive and in rand (the business is not VAT registered). Rounded to the cent at the end.

Worked example. Lawn 700 m², paving 150 m², beds 80 m², weekly.

| Line | Working | Per visit |
| :--- | :--- | :--- |
| Lawn, first 200 m² | 200 x R0.80 | R160.00 |
| Lawn, next 400 m² | 400 x R0.55 | R220.00 |
| Lawn, last 100 m² | 100 x R0.40 | R40.00 |
| Paving | 150 x R0.10 | R15.00 |
| **Essential** | | **R435.00**, so R1,740.00 a month |
| Beds | 80 x R0.55 | R44.00 |
| **Standard** | | **R479.00**, so R1,916.00 a month |
| **Premium** | Standard per visit, plus GreenCare large (600 to 1,200 m²) R540 a month | R479.00, so **R2,456.00** a month |

A lawn of 100 m² and nothing else: 100 x R0.80 = R80, below the R250 minimum, so R250 a visit.

### Spring special questions

| Key | Question | Answers and effects |
| :--- | :--- | :--- |
| `goal` | What do you want most? | Tidy: suggest Essential. Tidy with neat beds: suggest Standard, ask to measure beds. A thick green lawn all year: suggest Premium, ask to measure beds |
| `frequency` | How often should we come? | Every week: set Weekly. Every two weeks: set Fortnightly |
| `beds` | Do you have garden beds we should look after? | Yes: ask to measure beds, suggest Standard. No: nothing |
| `paving` | Do you have paving or a driveway to blow clean? | Yes: ask to measure paving. No: nothing |
| `dog` | Do you have a dog? | Yes: add Poop scoop. No: nothing |
| `pool` | Do you have a pool? | Yes: add Pool care. No: nothing |

The lawn is always measured. Deal row: free GreenCare first month when the visitor chose a thick green lawn (`goal:green`), on Essential and Standard (Free add-on). The reward from spec 024 (first cut free) stays as it is.

## Phases

Each phase is a thin slice: data, API, UI where it has one, tests, a check by hand.

### Phase 1: sliced prices and the package price

- Build: `Area Rate Slice` and the two settings, the third `pricing_method` value, the seed patch (items, bundles, group, slices, minimum R250), `area_pricing.get_sliced_amount` and `offer_pricing.get_package_prices(areas, frequency)`.
- Automatic: the worked example above to the cent, a lawn exactly on a slice edge, the minimum wins, a lawn over 1,200 m² with no GreenCare price is quoted, an empty rate table gives no price, the patch twice leaves one copy of each row.
- By hand: the settings page in Desk shows the slice table with the owner's rates.

### Phase 2: the campaign's questions and deals

- Build: `Campaign Question` and `Campaign Deal`, the Desk section on Campaign, the Spring special seed, `offer_flow.get_questions(slug)`.
- Automatic: the seed twice leaves one copy, a question's answers group in order, an unknown or ended campaign answers like spec 024, an invalid effect or a missing item is refused on save.
- By hand: edit an answer in Desk and see it in the next response.

### Phase 3: the guest API

- Build: `get_offer_flow`, `get_offer_quote`, `check_service_area`, `submit_offer_request`; the beds shape type end to end (`lawn_shapes`, `Address.custom_beds_area`, measure palette and toolbar).
- Automatic: shapes to areas on the server, a zone from the pin (inside, outside, no zone defined), packages priced from the answers with the suggested one first, add-ons and upsells from the answers, a deal that needs an answer, rate limits, nothing private in the answers, a lead with the consent text and no duplicate for the same phone.
- By hand: curl the four methods as a guest.

### Phase 4: the steps with real data

- Build: the address, questions, measure (the property measure editor, as a guest), plan (three packages, add-on switches, upsell cards, deals), details and finish steps bound to the API. `promoApi.ts` is no longer imported by the flow; the mock-only parts (layouts, house plot diagram) leave the flow.
- Automatic: Vitest for the flow state and the effect helpers; Playwright as a guest through the Spring special to the end.
- By hand: WebKit at 414 px and a laptop, light and dark, screenshots in `docs/`.

### Phase 5: the first-login guide on Home

- Build: the checklist becomes the guide (profile, property, card, billing day, notifications), `dismiss_home_guide`, remembered per user.
- Automatic: each item turns done from the data, the dismissal is per user and survives a new session, another user is unaffected.
- By hand: log in as a new customer, close the guide, log in again.

### Phase 6: account, subscription and the R1 card check

- Waits for the owner's answers (Open question 5). Spec 013 Phases 5 and 6 apply, with this spec's package as the plan.

## Tests

`portal/tests/test_offer_pricing.py`, `test_offer_flow.py`, `test_offer_api.py`, `test_home_guide.py`; Vitest next to the helpers; `frontend/e2e/offer-flow.spec.ts`. Backend tests run on `test-portal.local`.

## Out of scope

- Account creation, the subscription, the R1 card check and applying a deal to an invoice (Phase 6).
- Hedge measuring on the map, the complexity surcharge, VAT.
- A page for staff to edit the packages (Desk is enough).
- Spec 010 Phase 6 (referral through the same steps) follows after this spec.

## Open questions

1. ~~Lawn rate.~~ Answered by the owner (2026-12-02): start from the notes' matrix (R0.80, R0.55, R0.40, R0.30 per m² in slices, pavement R0.10, beds R0.55, hedge R1.20, minimum R250, complexity surcharge 10%). Production's current R0.25 per m² per visit (`SRV-MAINT-WEEKLY` plans, "Standard Yard Maintenance" R285, `SRV-MAINT-BIWEEKLY` R400 a month) stays on existing subscriptions; the offer flow prices new customers from the rows in Evergro Portal Settings, which staff edit in Desk.
2. **Pavement weed control** as a paid add-on exists on production (`SRV-PAVE-WEED` R3.22 per m² once-off, `SRV-PAVE-WEED-ADDON` R60 a month) and is offered with the R60 price. **Spring fertilisation** has only `MAT-FERT-BAG` with no price, so the free benefit uses a new item `SVC-FERT-LAWN`.
3. Should **Essential** offer weekly only? Built with both frequencies, as decided.
4. **Fortnightly** price: the notes say it is defined per job. Built as the weekly per-visit price with an uplift of 0%. What is the uplift? And is the 10% complexity surcharge only ever added by staff?
5. At the end of the flow, should a visitor get an account and a subscription straight away (Phase 6), or is a lead for the office enough until spring?
6. Should the new item codes (`SVC-GREENCARE-*`, `PKG-*` and so on) follow your pattern?
8. ~~Birthday month~~ Decided: 50% off after 6 consecutive months of active service. The invoice discount is **not built yet**: it needs a Premium subscription (Phase 6). It will be a discount on that month's invoice line driven by `User.birth_date` (exists, no new field). The referral discount already uses `additional_discount_amount` on the Subscription (one owner), so the birthday discount needs your choice: share that field, or use a Pricing Rule. Which?
9. Which Subscription Plan does each existing-client deal add (GreenCare size, a package upgrade, a seasonal add-on)? Until you say, accepting makes a ToDo for the agent.
10. **Terms conflict to confirm.** The SLA in the notes suspends service 7 days after an invoice is overdue and charges R20 a day from day 2. `frappe_paystack` spec 008 sends reminders on days 3, 7 and 14, adds a 10% fee on the third and pauses service at 30 days. The draft terms follow the SLA and do not mention the 10% fee or 30 days. Which is right, and which wins when both apply?
7. Does the SLA's "after 6 consecutive months" benefit need to be shown on the plan card as a note? Built as a note.

## Progress

- 2026-12-01: Spec written. Spec 013 points here.
- 2026-12-01: Owner corrections applied (Standard weed control, beds measure, birthday month, nested options explained, a clearer message when Google rejects the Maps key). Dev key shows "Maps Demo Key limit reached": the owner must enable billing on the Google Cloud project; the key was not touched.
- 2026-12-02: Phases 1 to 5 built on `feat/025-offer-packages-and-questions` (see the commits). Sliced prices and the package catalogue with the production add-on prices; Campaign questions and deals; guest API; beds as a third measure; the steps with real data; secret offer addresses; the ended-offer page with the standard flow; the first-login guide with the per-user dismissal; one `BrandLogo` component with the real logo; the one-screen offer page; the audience and the member-offer popup. Checks: see the report. Changed from the plan: add-on prices are per month and come from production; the 6 and 12 month benefit text changed to the owner's two Premium benefits; `isNewMember` became `isGuideShown` (so existing customers invited in the rollout see the guide too).
- Not done: Phase 6 (account, subscription, R1 card check, applying a deal or the birthday 50% to an invoice), spec 010 Phase 6, the Premium birthday discount, WebKit checks (Playwright's WebKit does not install here), screenshots of the member popup and the final logo set (the disk filled up), the real icon in Desk beyond the patch, and the `frappe_paystack` and `freepbx` email templates.
- 2026-12-02 (owner): a Campaign shows **Referral discount per friend** and **Referral discount cap** only when **Reward type** is **Referral discount**; one Campaign is made for referrals and the percent is set there (spec 010 Phase 6 reads it). The page label reads "N% off for every friend who joins". Also fixed: the catalogue patch failed on a fresh site (empty Product Bundle, Campaign fields not yet made), found by migrating `test-paystack.local`; the offer page now lists the three packages beside the offer, with no white strip.
- 2026-12-02 (round 3): the ten decisions of Decision 25 built. The Spring special and Standard prices seeds were rewritten as discovery questions (a patch replaces a campaign's questions only while they are still the first six). Changed from the plan: the guest City and Postal code are saved in the lead's note (CRM Lead has no city or postcode field, and a guest has no Address until they become a customer), and terms HTML is cleaned with an allow-list because `clean_html` removed the headings. Not done: a real crew photo or before and after for the question images (none exist in the repo, so the desktop shows three promises), WebKit, the map (owner is fixing the billing).
- 2026-12-02 (owner): late payment in the terms is a 10% late fee and a service pause at 14 days overdue, matching frappe_paystack spec 008 (`c694f98`). The seeded Spring and standard terms say so; open question 10 is closed. A site that already has terms keeps its text: staff edit the Campaign's terms, or clear the field and rerun the seed.
- 2026-12-02 (round 4): Decision 26 built. Changed from the plan: the measure step keeps its full-screen map (it has the shared progress bar on top, a "Got it, working out your price" notice, but no separate intro or summary screen); the standard campaign's image is not used as the landing fallback (a brand panel is); the referral page does not yet pass a Campaign to a new friend, so the override works through `Customer Referral.campaign` and spec 010 Phase 6 must set it. Pricing code was not touched (owner is deciding between the slice table and Price Lists).
- 2026-12-02 (price list phase): Decision 27 built. The worked example (700 m² lawn, 150 paving, 80 beds) is still R435 (Essential) and R479 (Standard, Premium) a visit, R1,740, R1,916 and R2,456 a month, also on `test-paystack.local` after a migrate. ERPNext refuses overlapping Item Prices, so a dated increase needs the old price to carry a Valid Upto the day before.
- 2026-12-02 (specs agent): Closed. The Items table above differs from the seed (`offer_catalogue.ITEMS`): `SVC-FERT-LAWN`, `CHG-CALLOUT` and `CHG-COMPLEX` are listed but not seeded (an early seed made `SVC-FERT-LAWN` on dev only), and `BEN-BIRTHDAY` and `BEN-LOYALTY-LABOUR` are seeded but not listed. The seed is the truth; spec 028 seeds `CHG-CALLOUT`. Remaining work: [026](../026-offer-conversation-and-recommendation.md), [027](../027-waitlist-outside-our-zones.md), [029](../029-offer-sign-up.md), [033](../033-member-offers-and-birthday-month.md); WebKit checks and the member popup screenshots in [040](../040-end-to-end-walk-through-and-polish.md).
