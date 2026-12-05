# Offer flow round 5

Date: 2026-12-05
Status: **Done** on `feat/048-offer-flow-round-5` (ask 9, the phone landing page, moved to spec 049).

## Problem

The owner went through the offer on 2026-12-05 and listed ten things. The clean-up can be unticked by someone whose lawn has not been cut in months, and offered to someone whose lawn was cut last week. The year upfront does not show how its price is made, and the month now does not say the first cut is free. The price shows before we know who the visitor is, and Start your plan is a long form. First visit days can fall on a public holiday. The measure map has no help on the map itself, the question pictures repeat the hero, and on a phone the landing page's hero is a thin strip over a lot of empty space.

## Goal

A visitor answers, draws, leaves their details, watches the price being worked out and then sees their plan; Start your plan asks only what is left (password, first visit day, how to pay, terms) under a summary of their details. Every rand on the screen is the one the invoice will have, with the working shown. No service day we offer is a public holiday. The clean-up follows the last-cut answer. The map, the questions and the landing page explain themselves on a phone.

## Decisions

The owner's ten asks of 2026-12-05 are binding: (1) "Longer than that" adds the clean-up ticked and locked, any other answer hides it; (2, 10) question images, with a small default photo library per question key instead of the hero; (3) a dismissible how-to at the top of the measure map; (4) no public holiday offered as a service, first visit or reschedule day, from the ERPNext Holiday List; (5) the annual working, "12 months less 10%" and less the free cut; (6) "R600 now (1st cut R140 FREE)"; (7) the working-out screen for everyone; (8) the order address, questions, measure, details with consent, working out, plan, Start your plan with a summary and Edit; (9) on a phone the hero stays a top banner, taller, with less empty space; the owner later replaced (9) with spec 049. Decisions the build agent took are also rows 203 to 214 in [the decisions file](../decisions-2026-12-02.md).

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Clean-up rule | On the server, in `offer_quote.get_add_ons`: the clean-up (`offer_pricing.CLEAN_UP`) is in the quote's add-ons only when an answer's effect adds it (the seeded "Longer than that"), and then it carries `isRequired: true`. Any other answer: it is not in the list at all. Sign-up (`offer_sign_up.get_valid_add_ons`) always adds a required add-on, whatever the browser sent, and refuses an add-on that is not in the quote. The plan shows a required add-on ticked with a lock and "Needed first: your lawn has not been cut in a while" and ignores taps. Your price in the portal (spec 045 Decision 8) has no questions and is not changed |
| 2 | Annual maths | The year is: 12 × the month (the lines' own amounts, once-off lines left out), less the annual discount on all twelve months, less the offer's first-month discount (the free first cut) in full. Before this spec the free cut came off first and the 10% was taken from the rest, which made the year R14 dearer on the owner's example (R7 866 against R7 852). `first_invoice_discount.get_year_discount` changes to the owner's order; the invoice hook and the screen both use it, so they agree. `get_choices` returns the working (`year.working`: `months`, `perMonth`, `total`, `annualPercent`, `annualDiscount`, `offerDiscount`, `offerLabel`), each part rounded to cents the way the invoice's `discount_amount` is |
| 3 | Month label | `choices.firstCutFree` is the rand amount of the free first cut on the first month when the only first-month discount is a free first cut (the campaign's reward or a kept deal). Then "Pay this month now" reads "R600 now (1st cut R140 FREE)". Any other offer discount keeps spec 043's wording. The year's working names the free cut "less your free 1st cut" and any other offer discount "less this offer's discount" |
| 4 | Flow order | `/offer/<c>/address` → `questions` → `measure` → `details` (name, mobile, email, consent; the same form for everyone, as the waitlist form was, so nothing tells a visitor outside our zones before the moment) → the working-out screen → `plan` (served) or `waitlist` (not served) → `start` (served and priced). The working-out screen shows on `details` while the waitlist request is sent, and on `plan` while the price is worked out, for at least `WORKING_OUT_MS`, with the same three lines |
| 5 | Start your plan | A new step `/offer/<c>/start`: a summary card with the name, mobile, email and address and one **Edit** link to `details?then=start`; then the password, first visit day, how to pay and the terms. A package we quote by hand (outcome `quote`, or a package with no price) uses the same step with only the summary, the terms and **Ask for my quote**, which sends the office the lead as before |
| 6 | Birthday | Leaves the offer: the details form is the waitlist form and Start your plan has only what the owner listed. A customer adds it in the portal under Profile, which already has it (spec 033). The lead note no longer has a birthday month |
| 7 | Consent | Ticked on the details step and kept in the flow's session state; every request sends `consent: 1` only when it was ticked. The server checks it as before |
| 8 | Public holidays | ERPNext's **Holiday List** of the default Company (`Company.default_holiday_list`). `public_holidays.get_holidays(start, end)` reads its Holiday rows (weekly offs too, if staff added them). `route_zones.get_next_open_day` skips a holiday to the next zone weekday, so the first visit (offer), Start this plan (portal) and the staff quote's start dates skip it; `visit_changes.get_reschedule_dates` leaves holidays out. Visits made from a subscription (spec 021) are not moved: staff move one by hand |
| 9 | Seeding holidays | Patch `seed_public_holidays` (and `public_holidays.seed()`): South Africa's public holidays of 2026 and 2027 from the Public Holidays Act: 1 January, 21 March, Good Friday, Family Day (Easter Monday), 27 April, 1 May, 16 June, 9 August, 24 September, 16 December, 25 and 26 December; one on a Sunday adds the Monday after ("Human Rights Day (observed)"), unless that Monday is already a holiday. A Company with no list gets a new **South Africa Public Holidays** list, set as its default. A list that does not cover a year is widened to cover it. Only missing dates are added. Safe twice. Election days are added by staff when they are declared |
| 10 | Question images | Desk wins: the Campaign Question row's **Image** (any row of the question; before, only the first row was read). Else a default photo by question key from `portal/public/images/questions/`, chosen in `offer_flow.QUESTION_PHOTOS` (goal, look, frequency: lawn; bother, beds, wow: beds; home, dog: dog; pool: pool; lastcut: overgrown). Else no picture: the promises list, never the hero |
| 11 | The photo library | Five pictures, `lawn`, `beds`, `dog`, `pool`, `overgrown`, as WebP in the app (served from `/assets/portal/images/questions/`). Agents may not download stock photos on this server, so the five are brand illustrations drawn for this spec; to use real photos, replace the files with the same names (WebP, 4:3), or set the Image on the Campaign Question in Desk |
| 12 | Map help | A white card at the top of the measure map: "How to measure", three short lines (tap the map for each corner, tap the first corner to close the shape, pick Grass, Paving or Beds first) and a close button. Closed, it stays closed for the visit (flow state); a **?** button brings it back. It replaces the old intro line |
| 13 | Address suggestions near Gauteng | `PlaceSearch.getSuggestions(input, bias)` takes an optional location bias; only the offer's street field passes `GAUTENG_BIAS`, a 50 km circle round Johannesburg and Alberton (-26.24, 28.08), still restricted to `za`. The map search of spec 030 passes nothing and is unchanged |
| 14 | Landing page on a phone | Not built here. Owner, 2026-12-05 (later): ask 9 is replaced by a new full-screen mobile landing page in spec 049. The landing page is unchanged by this spec |
| 15 | Progress bar | Stages address, questions, measure, details, plan, start, done |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Holiday List`, `Holiday` | Standard (ERPNext) | The public holidays no service day may fall on | Records only: the South Africa holidays of 2026 and 2027, and a list for a Company with none |
| `Company` | Standard | `default_holiday_list` names the list | None |
| `Campaign Question` | Ours (spec 025) | Its existing `image` field wins over the default photo | None |
| `Route Zone`, `Service Visit` | Ours | Open days and reschedule days skip holidays | None |
| `Subscription`, `Sales Invoice` | Standard | The year's first invoice takes the new discount order | None |

## Data

- Records: `Holiday` rows on the default Company's Holiday List; a **South Africa Public Holidays** list where the Company has none.
- Patch `portal.patches.seed_public_holidays`. Safe twice.
- Files: `portal/public/images/questions/{lawn,beds,dog,pool,overgrown}.webp`.
- No new field or setting.

## Phases

### Phase 1: public holidays

- Build: `public_holidays` service and the seed patch; `get_next_open_day` and `get_reschedule_dates` skip holidays.
- Check automatically: backend tests: the 2026 and 2027 dates with the Sunday rule, the seed twice, a list widened, open days and reschedule days skip a holiday.
- Check by hand: migrate `evergro.local`; the Evergro Company has the list with 2026 and 2027; the offer's first visit days skip 16 December.

### Phase 2: the clean-up follows the last cut

- Build: `isRequired` and the hidden clean-up on the server; sign-up adds a required add-on; the locked add-on on the plan.
- Check automatically: backend tests for both answers and for sign-up without the clean-up; Vitest for the locked add-on text.
- Check by hand: the plan after "Longer than that" and after "In the last two weeks" at 1280 and 414 px.

### Phase 3: the annual working and the free cut

- Build: the new year discount order, the working and `firstCutFree` in `get_choices`, the texts on Start your plan.
- Check automatically: backend test of the owner's example (12 × R740, 10%, R140 → R7 852) on the screen numbers and on a real yearly first invoice; Vitest for the texts.
- Check by hand: Start your plan with the Summer special at 1280 and 414 px.

### Phase 4: the new order and Start your plan

- Build: the details step as the contact form for everyone, the working-out screen on details and plan, the `start` step with the summary and Edit, the progress stages, the request path for a quote.
- Check automatically: Vitest for the flow helpers; Playwright `offer-flow`, `offer-sign-up`, `offer-waitlist`, `offer-referral` in the new order.
- Check by hand: the whole flow at 1280 and 414 px, served and not served.

### Phase 5: map help and Gauteng suggestions

- Build: the help card and its **?**; the location bias on the offer's street field.
- Check automatically: Vitest for `getSuggestions` with and without a bias; Playwright: the help closes and comes back; the autocomplete test sees the bias.
- Check by hand: the measure step at 1280 and 414 px.

### Phase 6: question pictures

- Build: the five pictures, `QUESTION_PHOTOS`, the image from any row, no hero fallback.
- Check automatically: backend tests for Desk winning, the default by key and none.
- Check by hand: the questions at 1280 px (the picture shows on a desktop only).

### Phase 7: landing page on a phone

Dropped: spec 049 builds a new full-screen mobile landing page instead (owner, 2026-12-05). Nothing of it was started here.

## Tests

- Backend: `test_public_holidays` (new), `test_offer_clean_up_rule` (new), `test_sign_up_payment`, `test_offer_flow_images` (new), `test_visit_changes`, `test_offer_sign_up`.
- Vitest: `plan.test.ts`, `paymentChoice.test.ts`, `places.test.ts`, `usePromoFlow.test.ts`.
- Playwright: `offer-flow`, `offer-sign-up`, `offer-waitlist`, `offer-referral`, `offer`, `offer-address-autocomplete`.

## Out of scope

- Moving visits a subscription already made off a holiday.
- Election and other ad hoc holidays (staff add them to the list).
- Real stock photos (Decision 11).
- Changing Your price in the portal.

## Open questions

None. Decisions taken without the owner are in the decisions file.

## Progress

- 2026-12-05: Spec written.
- 2026-12-05: Bug from the owner, fixed first: on Home the member offer popup's **Not now** and **Yes please** did nothing. Chromium could not reproduce it, at 414 and 1280 px, with mouse or touch. The cause, read in the browser: frappe-ui 1.2's Dialog puts the content in a fixed `overflow-y: auto` container, and that container inherits reka-ui's `pointer-events: none` from the body; only the content has `auto`. iOS Safari does not hit-test children of a pointer-events-none scroll layer, so taps never reached the buttons. Fix: `index.css` gives the open container `pointer-events: auto` (decisions #203). It also covers **Move this visit**, the only other frappe-ui Dialog. Tests: `member-offer.spec.ts` now taps Not now, Yes please and beside the popup, and checks the container's pointer events. The new Not now test failed on the old bundle and passes after the build. `visit-changes` and `dialog-no-shift` pass. Production has the same component, so the fix reaches it with the next deploy. WebKit cannot start on this server, so the owner should confirm on the iPhone.
- 2026-12-05: Phase 1 done. `public_holidays` (the Act's dates, Easter by the Gregorian algorithm, the Sunday rule) and the patch `seed_public_holidays`. `route_zones.get_next_open_day` steps over a holiday by a week, so the offer's first visit days, Start this plan and the staff quote's start dates all skip it. `visit_changes.get_reschedule_dates` leaves holidays out. `evergro.local` had no holiday list on Evergro; it now has **South Africa Public Holidays** with 27 dates. Tests: `test_public_holidays` (6), `test_route_zones`, `test_visit_changes`, `test_offer_subscription`, `test_offer_sign_up` OK.
- 2026-12-05: Phase 2 done. `offer_quote.get_add_ons` offers the clean-up only when an answer adds it, and marks it `isRequired`. `offer_sign_up.get_valid_add_ons` adds a required add-on the browser left out and still refuses one that is not offered. The plan shows it ticked with a lock and "Needed first: your lawn has not been cut in a while", and `getStartingAddOns` keeps it ticked over an earlier choice. `OfferAddOn.isRequired` is optional, because Your price does not send it. Two referral tests chose the clean-up without the answer; they now answer "Longer than that". Tests: `test_offer_clean_up_rule` (5), `test_referral_sign_up`, `test_offer_flow`, `test_offer_api`, `test_add_on_prices`, `test_offer_subscription` OK; Vitest `plan.test.ts` (18). The Playwright plan checks move to Phase 4 with the new order.
- 2026-12-05: Phase 3 done. Changed from the plan: the free cut on the year is now the month's own per-line discount (`first_invoice_discount.get_month_offer`), not one twelfth of the year's percents. The two differed by up to R2, because the month's invoice takes the discount off each unit rate and rounds it to cents, and the screen would have shown two "free cut" amounts. `get_year_parts` and `get_year_discount` now take one month's (item, rate, quantity) rows; `apply_year_discount` gives the invoice's rows divided by the months. `get_choices` returns `firstCutFree` (perMonth less the month now, when the only first-month discount is a free first cut: `offer_sign_up.is_free_cut_only`) and `yearWorking`. The year card lists 12 × the month, less 10%, less your free 1st cut, and You pay now. The month reads "R600 now (1st cut R140 FREE)". Tests: `test_sign_up_payment` (16, with the owner's example 8 880 − 888 − 140 = 7 852, and a real yearly first invoice equal to the screen), `test_first_invoice_discount`, `test_offer_sign_up`, `test_referral_sign_up` OK; Vitest `paymentChoice.test.ts` (6), `keys.test.ts`.
- 2026-12-05: Phase 4 done. The details step (`DetailsView`) is now the contact form for everyone: name, mobile, email and the consent tick, no terms and no birthday. Outside our zones it sends the waitlist request under the working-out screen. Inside, it goes to the plan, which works the first price out under the same screen for at least `WORKING_OUT_MS`. The new `/offer/<c>/start` (`StartView`) shows the details as a summary with **Edit** (to `details?then=start`, whose button then reads **Save** and comes straight back), then the password, first visit day, how to pay and the terms. A package we quote by hand asks for the quote there. `getOfferRequest` builds every request from the flow state (consent from the tick). `getContactError` and `getStartError` replace `getSignUpError`. The plan and Start your plan send a visitor without details back to the details step. Changed from the plan: `MeasureStepView` was rebuilt here, help card included (Phase 5), because its next step changed. Tests: Vitest (269), Playwright `offer-flow` (new order, Edit and Save, the locked clean-up), `offer-sign-up` (4, with the month's "(1st cut R… FREE)" and the year's working), `offer-waitlist` (the served visitor sees the same form and moment), `offer-referral`, all pass. `walkthrough.spec.ts` and `docs-screenshots-offer.spec.ts` follow the new order.
- 2026-12-05: Phase 5 done. The how-to card sits at the top of the measure map, in one column with the Got it line, the error and the buttons, so none of them cover each other. It names Grass, Paving or Garden beds, then the corners and how to close a shape, worded for a mouse or for touch. Closing it is kept in the flow state, and a **?** beside Move pin brings it back. It replaces the old intro line. `PlaceSearch.getSuggestions` takes an optional `LocationBias`; only `StreetAddressInput` passes `GAUTENG_BIAS`, and the map search sends none. Tests: Vitest `places.test.ts` (9); Playwright `offer-address-autocomplete` (reads the bias Google gets), `offer-waitlist` (the help closes, stays closed after a reload and comes back; this commit also holds the Phase 4 waitlist changes).
- 2026-12-05: Phase 6 done. `offer_flow.get_questions` takes the Image from any row of a question (it read only the first row before), then `QUESTION_PHOTOS` by key (`/assets/portal/images/questions/<name>.webp`), else none. The questions step no longer falls back to the hero, so a question without a picture shows the promises. The five pictures are brand illustrations (deep green, mowing stripes, the brand yellow), drawn as SVG and rendered to 1200 × 900 WebP (9 to 32 KB). Real photos may replace them with the same names (Decision 11). Tests: `test_offer_flow` (20, 4 new).
- 2026-12-05: Found in the browser at 414 px (Spring special, Standard): the month said "1st cut R430,80 FREE" while the year's working took off R430,32, and the year's lines added up to R17 981,52 under "You pay now R17 982". Both came from the invoice rounding its total to the rand. Fix: `firstCutFree` is the per-line discount both invoices take (R430,32), and `yearWorking.rounding` is the invoice's rounding adjustment, shown as "Rounded to the rand +R0,48" only when it is not zero. Tests: `test_sign_up_payment` (the lines plus the rounding equal the year exactly), Vitest `paymentChoice.test.ts` (7). Screens checked at 1280 and 414 px in Chromium: questions with the default pictures, the measure help open and closed, details, the working-out screen, the plan with the locked clean-up, Start your plan and its payment cards. Shots are in `~/frappe-bench/.claude/walkthrough/2026-12-05/048-*.png`.
- 2026-12-05: Final runs. Playwright `offer`, `offer-flow`, `offer-waitlist`, `offer-referral`, `offer-sign-up`, `offer-address-autocomplete`, `member-offer`, `property-price` and `visit-changes`: 75 pass. `property-price` had one stale expectation from spec 046 (the fortnightly uplift of 30% makes R958 R1 245,40), updated here. Backend modules `test_public_holidays`, `test_offer_clean_up_rule`, `test_sign_up_payment`, `test_first_invoice_discount`, `test_offer_flow`, `test_offer_api` and the others listed above pass. Vitest 270 and the type check pass. `ruff` is clean.
