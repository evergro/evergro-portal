# End-to-end walk-through and polish

Date: 2026-12-02
Status: **Draft.** The last spec of the build stage. Runs after specs 026 to 036 and 039 are built (037 and 038 are blocked and are not walked).

## Problem

Each spec checked its own screens, but nobody has used the whole system as one customer and one staff member would, on a phone and a laptop, from the first offer to the first visit. Bugs between specs (a link to a moved screen, a price that differs between two screens, a setting a later step needs) only show up that way.

## Goal

A walk-through agent follows the two checklists below on `evergro.local`, on a phone width in WebKit and on a laptop in Chromium, records every problem with a screenshot, fixes the small ones, and lists the rest for the owner. At the end both journeys work without help and without a phone call.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where | `evergro.local` only (production is spec 038). The bench is already running; never stop it |
| 2 | Devices | Phone: Playwright `webkit` at 414 × 896 (the owner's iPhone XR). If WebKit will not install on the server (spec 025 Progress), Chromium at 414 px plus a list of screens for the owner to open on the iPhone with `?v=N` (memory: Safari caches). Laptop: Chromium at 1280 × 900 |
| 3 | Light and dark | The customer portal is light only (DOCS.md). The offer pages are dark by design. Desk in its default theme |
| 4 | Fresh data | A seed `portal.tests.walkthrough_seed` (bench execute) makes a clean starting point: no Route Zone, an empty Campaign list apart from the seeded ones, a staff user with Sales Manager, and removes only what an earlier run of this seed made. Owner decision of 2026-11-30: other dev clutter stays |
| 5 | Known dev faults to clear first | (a) the dev-only leftover offer items from an early seed (`SVC-POOP`, `SVC-POOL`, `SVC-CLEANUP` in **Offer Add-ons**, which make duplicate add-ons, and `SVC-WEED-PAVE`, `SVC-FERT-LAWN`, `BEN-WEED-WINTER`, `BEN-FERT-SPRING`, `BEN-PRIVILEGE`, `BEN-FIFTH-WEEK`): disable them, do not delete; (b) the payments e2e test overwrites the demo address (order.md): make it restore the address; (c) `test-portal.local` needs an `/etc/hosts` line for the PDF test: list it for the owner |
| 6 | What gets fixed | A fix the size of a copy change, a spacing, a broken link or a missing guard is made on a `fix/040-<what>` branch with a test where it can have one. A design question or anything bigger goes on the owner's list in Progress, not built |
| 7 | Evidence | A screenshot for each step (`~/frappe-bench/.claude/walkthrough/2026-MM-DD/<journey>-<step>-<device>.png`, outside the repo), and the guide screenshots in `docs/images/guides/` refreshed where a screen changed |

## Doctypes

Every doctype of specs 001 to 039 is touched by reading; none is added. The walk-through seed writes only demo records.

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| All of the above specs | Both | Walked | None |

## Data

The seed module `portal/tests/walkthrough_seed.py`. No new field.

## Phases

### Phase 0: clear the known faults

- Build: Decision 5 (a) and (b), the seed.
- Check automatically: the offer's add-on list has no duplicates; the payments e2e test leaves the demo address as it found it.
- Check by hand: `/offer/standard` add-on list on a phone.

### Phase 1: the employee journey (laptop, then phone for Desk pages staff use on the road)

Checklist (tick each in Progress, with the screenshot name):

1. Log in to Desk as the walk-through staff user. Open **Evergro**: the setup guide shows step 1 **Draw your Route Zones** first (spec 031).
2. Draw a Route Zone round the demo suburb, using the map's **search** to get there (spec 030); weekday Tuesday, capacity 8, crew an Employee Group of two. The guide ticks step 1.
3. Walk steps 2 to 10 of the guide. Each opens the right screen; each ticks when done. Note any step whose words do not match the screen.
4. **Item Price**: change the first lawn slice price by a dated new price (old price ends yesterday). The offer flow shows the new price; nothing else changed.
5. Open a lead's Address made by an offer request (from the customer journey below, or the seed): the map shows the drawing; tick **Verified by staff**; the map stays visible and read only (spec 030); a search still moves it.
6. **Make customer** (a lead's Address), then **Make quotation**: Premium, weekly, poop scoop. The total equals the offer screen for the same drawing to the cent (spec 028).
7. Submit the quote. Over R5,000 it asks for founder approval (spec 035).
8. Open the quote link in a private window (customer side), accept it (spec 035). Back in Desk, the quote is followed up no more; a Subscription exists and the Quotation's `custom_subscription` names it.
9. On the Subscription: **Create visits now**. Visits appear on Tuesdays; a visit's budget shows hours from the package lines (spec 028 Decision 12).
10. **Properties by zone** lists the property; the zone map shows its pin (spec 034). Move it to a Thursday zone: later untouched visits move, the notice email is in the Email Queue.
11. **Waitlist by area** shows any waiting people; drawing a zone over one makes a ToDo (spec 027).
12. **Portal Rollout**: invite the customer (spec 017); read the invite in the Email Queue.

### Phase 2: the customer journey (phone in WebKit, then laptop)

Checklist:

1. As a guest open `/`, then the Spring special at `/offer/<slug>`: the offer, the Google rating (spec 039), **Terms and conditions** opens and closes, the page does not scroll.
2. **Get my price**: address with city and postal code.
3. The eight questions (spec 026): no hint lines, each reply shows, the progress bar moves, Back works, a refresh keeps the place.
4. Measure: search a place, draw grass with Add point (touch) and with clicks (laptop), add paving and beds, Move pin and Done.
5. Plan: the recommended package with **Why we recommend it** from the answers and the drawing; the other two beside or below; add-ons ticked from the answers; **Every week instead** when the answer meant fortnightly.
6. Details: name, phone, email, password, optional birthday with the reason, **I accept the terms and conditions**, a first-visit day from the zone's open days.
7. **Start my plan**: logged in at once, the card page with the recurring consent; pay R1 with the Paystack test card (or the mocked page on dev); the success screen shows the first visit date and the monthly price (spec 029).
8. The four tabs: **Home** (the guide with what is left, the next visit), **Schedule** (the visits on Tuesdays), **Support** (call and WhatsApp), **Account** (profile, properties with the drawing locked once staff verify, payments with the card and billing date, notifications, refer a friend).
9. Refer a friend: share the link; open it in a private window: "{first name} invited you" on the referral offer (spec 032).
10. Out of area: a new private window, a pin far outside every zone: questions, measure, details, the working-out lines, then **We're not in {suburb} yet** (spec 027). No price at any point.
11. A member offer popup as the existing customer (spec 033) and accepting it: the plan shows the add-on.
12. Install to the home screen (spec 036) on the phone, if the device allows it in the test.

### Phase 3: polish and report

- Build: the small fixes (Decision 6), each with its test; the refreshed guide screenshots; the leftovers spec 025 listed as not done: screenshots of the member offer popup and the Evergro icon in Desk where the patch did not reach (the app switcher and the favicon of `/app`).
- Check automatically: the full backend suite on `test-portal.local`, Vitest, typecheck, ruff and every Playwright spec pass.
- Check by hand: both checklists again, start to end, with no failure. Report: what passed, what was fixed (commits), and the owner's list.

## Tests

The existing suites; a test for each fix.

## Out of scope

- Production (spec 038), new features, design changes (owner's list).

## Open questions

None.

## Progress

- 2026-12-02: Spec written from the owner's notes of 2026-12-02 (item 10).
- 2026-12-02: **Phase 0 done.** `portal/tests/walkthrough_seed.py` (`bench --site evergro.local execute portal.tests.walkthrough_seed.seed`) disables the nine leftover offer items (D5 a) and makes the staff user `walkthrough-staff@example.com` (Sales Manager, Sales User, no password). Run on `evergro.local`: the Offer Add-ons group now has six enabled items, one each. The payments e2e test reads the payer details first and writes them back in a `finally` (D5 b); run on `evergro.local`, the demo address was the same before and after. Tests: `test_walkthrough_seed.py` (3 pass on `test-portal.local`), `payments.spec.ts` edit-details test passes. Hand check: the Standard prices plan step at 414 px in Chromium lists six add-ons with no duplicate (`~/frappe-bench/.claude/walkthrough/2026-12-02/phase0-addons-phone.png`). WebKit does not start on the server (missing system libraries such as libgstgl and libavif), so the phone check ran in Chromium; the owner can open `/offer/<slug>/plan` on the iPhone. Changed from the plan: the seed deletes no Route Zone or Campaign (decisions of 2026-12-02 #40) and disabling is done by the seed, not a patch (#41). Still for the owner (D5 c): add `127.0.0.1 test-portal.local` to `/etc/hosts` for the PDF test. Seen but not fixed here: the clean-up add-on reads "R650 a month" though it is once-off (spec 029 D9 owns it); the plan line still says "VAT exclusive" (spec 026 D12 owns it).
- 2026-12-03: **Phases 1 to 3, first pass (time-boxed to 90 minutes).** The walk-through is now a Playwright spec, `frontend/e2e/walkthrough.spec.ts`, which runs only with `E2E_WALKTHROUGH_DIR` set: the customer journey (landing, Spring special, address, questions, measure, plan, details, sign-up, card check with Paystack mocked, success, Home, Schedule, Support, Account, properties, payments, notifications, refer), the out-of-area guest (to the waitlist) and the employee screens (Evergro workspace and setup guide, Route Zone list and new zone with search, a verified Address with the read-only map, Quotation, Subscription, Service Visit, Properties by zone, Waitlist by area, Portal Rollout, and the quote link page), each at 1280 × 900 and 414 × 896 in Chromium (WebKit does not start on this server). The staff user logs in with `walkthrough_seed.start_session` (no password; only the walk-through staff or an `@example.com` login). Result: all six journeys pass and no screen scrolls sideways at either width. Screenshots: `~/frappe-bench/.claude/walkthrough/2026-12-03/<journey>-<step>-<laptop|phone>.png`. Run again with `E2E_WALKTHROUGH_DIR=~/frappe-bench/.claude/walkthrough/<date> npx playwright test e2e/walkthrough.spec.ts --workers=1` in `frontend/`. Changed from the plan: the map cannot draw on dev (the Google key has no billing), so the drawing is put in the flow state as the offer tests do; Desk steps that need a hand (drawing a zone, Make quotation, Start subscription, Create visits now, a dated Item Price) were opened and screenshotted, not clicked through, for lack of time. Decisions of 2026-12-02 #125 to #129.

  Issues found (ticked = fixed on this branch):

  - [x] The plan showed the package price alone (R1 678,40) and the success screen the price with the suggested poop scoop (R1 928,40): the visitor first saw what the card pays after signing up. The plan now shows "R1 928,40 a month with your add-ons" above **Continue** (Vitest `plan.test.ts` `getMonthlyTotal`; checked at 1280 and 414 px; the guide `price-packages-and-offer-questions.md` says so).
  - [x] Office staff (Sales Manager) could not open **Service Visit** ("No permission for Page"): step 9 of the employee journey could not be checked. Sales Manager now reads visits, no write or delete (`test_visit_permissions.py`, failed before the migrate, passes after).
  - [x] `properties.spec.ts` "plans with their status" and "Access notes too long" (and "lists every property" on a slow run) failed because the home tests' `make_new_member` empties the demo customer's access notes. The spec now runs `seed_properties` first: 7 of 7 pass.
  - [x] `payments.spec.ts`: line 161 passes alone and in the file; four other tests (Active Card, one-tap pay, declined card, guest link) failed because `make_new_member` also deletes the demo card. The spec now runs `seed_payments` first: 11 of 11 pass, and `home`, `properties` and `payments` in one run pass 24 of 25.
  - [ ] Still open: `payments.spec.ts:171` (was 161, "edits their details at checkout") fails when `home.spec.ts` runs before the whole payments file, every time (3 of 3 runs). It passes alone, with the payments file alone, and with home plus only this test. **Save details** finishes (the button goes) but the summary never shows "1 Checkout Test Street, Checkout City, 9999" within 5 s. The checkout frame's own requests are not in the Playwright trace, so the next step is a screenshot of the frame at the failure, and reading what the payments tests before it (one-tap pay, declined card) leave on the demo customer after `make_new_member`.
  - [ ] **Portal Rollout** (step 12) answers "You don't have access to Report: Portal Rollout" for Sales Manager; it is System Manager only. Left for the owner (#127).
  - [ ] When no garden beds are drawn, Standard costs the same as Essential (R1 678,40 each) because its extra item is priced from the beds; the cards look like a pricing mistake. Owner's call: hide Standard, say "no beds drawn", or keep (spec 026 D6c).
  - [ ] Properties lists the poop scoop add-on as "Weekly Dog Poop Scoop - Monthly Add-On · Monthly", and the plan as "Essential package, weekly · Weekly": the Subscription Plan names repeat or contradict the frequency column. Rename the plans or show only one of the two.
  - [ ] Dates are written two ways: "Tuesday 8 December" (success) and "08 December 2026" (Home, Schedule). Pick one format.
  - [ ] Portal headings are in Title Case ("Your Payments", "Pay Current Invoice", "My Properties", "Notification Settings", "Refer a Friend") although the rules ask for plain English; this is the mockup's look, so not changed here.
  - [ ] The quote link page prints "R1 000" (no cents) where the portal prints "R1 678,40". Small, owner's call.
  - [ ] The new Route Zone map opens on a rural town, not on Johannesburg; search works.
  - [ ] **Waitlist by area**'s breadcrumb says "Frappe CRM" instead of "Evergro".
  - [ ] On dev the Payments billing date says "Save a card first" after the card check, because Paystack's webhook cannot reach `evergro.local` (memory note); check on production.
  - [ ] The Evergro setup guide does not show on a phone (Frappe hides onboarding on mobile, spec 031); the shortcuts and staff guides do.
  - Seen, by design: "Why we ask" under each question (spec 026 D3); the out-of-area details step still says "Where do we send your offer?" (spec 027 Decision 1); Payments sits low on a phone (`ThumbPage`, thumb reach).
  - Seen, left to the next agent as asked: the card page is titled **Active Card** above "No card yet" (the Add card/R1 clarity work); back-button loops, iOS input zoom, the map marker, the dog question, skip/reschedule, push and pay in full were not looked at.

  Left for lack of time: the refreshed `offer-plan-recommended-*` guide screenshots (they were taken by hand with a drawing of lawn, paving and beds, and do not yet show the total line), the full backend suite and every Playwright spec in one run, steps 4 to 9 of the employee journey clicked through by hand (dated Item Price, Make customer and Make quotation from an Address, founder approval, accepting the quote and Start subscription), the referral page in a private window, the member offer popup and the install prompt.

  iPhone checks for the owner (Safari, add `?v=3` to dodge the cache): `/offer/<spring slug>` then the plan step (the new total line above **Continue** must not cover the cards), the details step, the card page after sign-up, `/portal` Home, Schedule, Account → My Properties and Your Payments, and `/quote/<name>?key=…` from a follow-up email.

  Tests run: Playwright `properties.spec.ts` 7 pass, `payments.spec.ts` 11 pass, `walkthrough.spec.ts` 6 pass; Vitest 210 pass; typecheck passes; backend `test_walkthrough_seed` 4 pass and `test_visit_permissions` 7 pass on `test-portal.local`; ruff check and format pass.
- 2026-12-03: **Final walk-through 2026-12-03** (branch `fix/final-walkthrough-2026-12-03`, from `main` with specs 025 to 044 merged). Migrate and build on both sites under the lock.

  Suites. Backend, full, on `test-portal.local`: 852 tests, 1 error, the invoice PDF test (`test_download_returns_the_invoice_pdf`: wkhtmltopdf cannot resolve `test-portal.local`; needs `127.0.0.1 test-portal.local` in `/etc/hosts`, no sudo here, for the owner). `test_visits_api` wrote its dates with the year 2026 and expected "Thursday 4 June" with no year, so it broke on 1 January 2027: it now uses this year and last year and works out the weekday; checked by running it with the clock at 10 March 2027 (old: 2 failures, new: 16 pass). Playwright, all 49 files, one worker, quiet server: 202 passed, 12 failed, 69 skipped (the docs-screenshot and walk-through specs). Each failure rerun alone or fixed:
  - [x] `payments.spec.ts:171` (edit details at checkout, after `home.spec`): root cause found. The checkout edits the newest Billing address; the demo customer has two (24 Jacaranda Lane, and 8 Oxford Road with the suburb Rosebank in `address_line2`). `make_new_member` in the home tests touches both, so the second became the newest, and the summary then read "1 Checkout Test Street, Rosebank, Checkout City, 9999", never the text the test waits for; the restore in `finally` then wrote to the other address, which made `properties.spec.ts:24` fail after it. `seed_payments` now puts the first address back (which makes it the newest). `home`, `payments` and `properties` in one run: all pass. Seen in `frappe_paystack`, not changed here: the checkout's edit form has no suburb field, so a new street keeps the old suburb.
  - [x] `billing-day.spec.ts:69` and `:81`: E2E Other Customer had an overdue invoice from a hand check's subscription of 2026-11-30, which blocks a change of billing day. `give_card_and_clear_billing_day` now cancels the customer's subscriptions and removes its invoices first.
  - [x] `customers.spec.ts` (3 tests): the person's last chosen customer is remembered (`portal_customer` user default) and a run that stopped half way had left Demo Gardens. A `beforeEach` clears it (`e2e_seed.clear_active_customer`).
  - [x] `offer-referral.spec.ts:55`: drew only grass, and Standard shows only with beds since spec 041. It now draws beds too.
  - Flaky under load, pass alone: `foundation.spec.ts:20` (login slower than 30 s), `property-location.spec.ts:50` and `:77` (857 m² against 856 m² once), `refer.spec.ts:59` (`ERR_EMPTY_RESPONSE` from the dev server).

  Walk-through: `walkthrough.spec.ts` now also covers 1440 px, the three payment choices at sign-up, the member offer popup (offer, property, done), the referral link as a guest, the bell (list on a phone, side panel on a laptop), the push card and the push switch in the installed app (the test fakes standalone, https and an unasked permission), skip and reschedule as the customer and Accept as staff (on a phone through Desk's ... menu), and the Service address filter on a Desk Subscription. All 18 journeys pass at 1280, 1440 and 414 px (the 1440 customer journey once showed "Something went wrong" at sign-up with no Error Log; it passed on the rerun, and the test now prints the server's answer if it fails again). No screen scrolls sideways. Screenshots: `~/frappe-bench/.claude/walkthrough/2026-12-03-final/`.

  Screenshot review (each png read):
  - [x] Payments without a card showed no **Add a card**: Frappe sends no `message` when a method returns None, so the card read is `undefined`, not `null`, and the prompt never showed for a real customer without a card. The e2e test mocked `{message: null}`; it now mocks `{}` as the server answers (failed before the fix, passes after).
  - [x] Notification list: "R 1 250.00" (ERPNext style) next to the portal's "R1 250,00". Notifications now write "R1 250,00" (`test_notification_events` updated first, failed, then passed). Decisions #175.
  - [x] Referral notification said "paying client"; now "active plan", as the referral card says.
  - [x] Pay this month now: R1 505 under "R1 928,40 a month" with no reason. It now says "with this offer's discount" and names the monthly price after (Vitest). Decisions #177.
  - [x] Plan, desktop: Premium showed "R419,60 a visit" like Essential at R540 more a month. The line now adds "+ R540 a month". Decisions #178.
  - [x] Card page straight after sign-up and Notification settings in the installed app: two cards under an empty band on a phone. Both read from the top now. Decisions #176.
  - [ ] Money: cents only when there are cents (R1 505, R1 928,40); only the quote page always shows cents. Kept; owner's call (#179).
  - [ ] Member offer: "We add Weekly Dog Poop Scoop - Monthly Add-On to your plan" and Properties "Essential package, weekly +1 · Weekly": Subscription Plan names. Rename the plans (data), owner.
  - [ ] Referral page for a guest: the pill says "Refer a friend" and the title repeats the reward ("YOUR FIRST CUT IS ON US" over "First cut free"): campaign texts, owner.
  - [ ] Desk Service address suggestions show the address name and "South Africa", not the street (Frappe's standard `address_query`); the filter itself works.
  - [ ] Waitlist step: the progress bar stops short of the end on the last screen.
  - [ ] Dev only: Payments says "Save a card first" after the mocked card check (no webhook on dev); the setup guide's **Choose who follows up** is open on dev, so every new drawing logs "Drawing check has no agent".
  - Checked, no fault: landing (real rating 4.9 from 25, no invented numbers), offer, address, questions, measure, details, success, Home, Schedule, Support, Account, Refer, waitlist, notifications list and panel, push card, skip and move dialogs (dates as "Monday 7 December"), staff workspace and setup guide, Route Zone list and new, address list and verified map, Quotation, Subscription, Service Visit (request headline, Accept and Decline), Properties by zone, Waitlist by area, Portal Rollout, quote link (R1 000,00). The side menu stopping at 900 px and the tab bar in the middle of phone shots are full-page screenshot artefacts (decisions #142).

  iPhone checks for the owner (Safari, `?v=4`): the details step's three payment cards, Payments without a card, the card page after sign-up, Notification settings and the bell list, a visit's Move dialog.
- 2026-12-04: **Polish round after the final walk-through** (supervisor's list). Decisions #180 to #183.
  - [x] Desk Service Address suggestions showed "South Africa": a Property Setter `Address-main-search_fields` (`address_line1, address_line2, city`, a fixture) makes every Address link show and search the street, suburb and city. The Subscription's party filter still applies (`test_address_search`, the search-fields test failed before the migrate; walk-through `staff-09-subscription-service-address-laptop.png` shows "24 Jacaranda Lane, Johannesburg" and "8 Oxford Road, Rosebank, Johannesburg" only).
  - [x] Plan names: the portal names a plan from its Item ("Standard package", "Weekly Dog Poop Scoop", ", paid yearly" for a yearly plan) with how often once beside it; a plan staff named by hand keeps its name. Used by Properties and the member offer ("We add Weekly Dog Poop Scoop to your plan"). Changed from the ask: no plan is renamed by a patch, because plan names are the Subscription Plans' document names, linked from every subscription and used by the plan seeds; the item names come from production. Noted in spec 038 open question 3 (`test_property_plan` updated first and failed, then passed).
  - [x] Referral page: the reward pill is hidden when the headline already names it ("Your first cut is on us"), and the pill names the friend ("E2E invited you") instead of the campaign "Refer a friend" (Vitest `offerText.test.ts`, `offer-referral.spec.ts`).
  - [x] Waitlist progress bar: it is full (100%); the walk-through shot was taken during the bar's 700 ms slide. The walk-through now waits 900 ms before each shot; the retaken shot shows a full bar.
  - [x] Birthday at sign-up: the portal's calendar (`AppDatePicker` with a new `dark` look, the profile's own picker and its "no later than yesterday" rule, now `getLatestBirthday` in `useProfile.ts`) instead of the browser's mm/dd/yyyy field. The calendar popup was see-through on the dark offer pages (their `color-scheme: dark`); it is light there too now. The full date is still saved, as the profile saves it.
  - Money: unchanged (cents only when there are cents).
  - Tests: backend `test_address_search`, `test_property_plan`, `test_member_offer_plans`, `test_properties`, `test_member_offers` pass; Vitest 241 pass; typecheck and ruff pass; Playwright `offer-referral`, `offer-sign-up`, `offer-waitlist`, `offer`, `property-price`, `properties`, `member-offer`, `profile` 82 pass; walk-through customer (1280 and 414), out-of-area (414), member offer and referral (1280 and 414) and employee (1280) pass.
