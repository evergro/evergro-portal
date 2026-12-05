# Owner review fixes of 2026-12-03

Date: 2026-12-03
Status: **Done** on `feat/041-owner-review-fixes` (2026-12-03), apart from the payments e2e note in Progress.

## Problem

The owner used the portal on a laptop and an iPhone on 2026-12-03 and listed what got in the way: Back loops between two screens, iOS zooms into every field, adding a card does not say it costs R1, the map's crosshair does not show where the point lands, a new customer's notification screen looks unsaved, Desk offers any address on a subscription, and the Google reviews do not show on a desktop. The supervisor's review of the walk-through screenshots (spec 040) added invented landing numbers, a short side menu, wrong referral wording and a few smaller slips.

## Goal

A customer can move around the portal, add a card and fill in forms on a phone without surprises, and every number the public pages show is real. Staff in Desk can only pick a customer's own garden for a subscription, and a new customer has one address.

## Decisions

The owner's answers of 2026-12-03 are binding and are not re-decided here. Decisions taken by the build agent are also rows 130 and up in [the decisions file](../decisions-2026-12-02.md).

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where Back goes | Always to the logical parent route (one level up the URL, never above Home). When the previous history entry is that parent, Back is the browser's back (it keeps the scroll place); otherwise it replaces the current entry with the parent, so the history never ping-pongs |
| 2 | iOS zoom | One global rule: every `input`, `select` and `textarea` is at least 16 px on screens narrower than 768 px. iOS Safari zooms into a field whose text is smaller than 16 px |
| 3 | Adding a card | The **Add card** entry on Payments is a button that opens the card check (`/portal/account/payments/card`). The card check says up front that it is a R1 payment that is credited on the next invoice, and its button says **Pay R1 to add your card** (amount from the setting) |
| 4 | The dog answer | Removed from the seeded access question by a patch that only touches a campaign whose question still holds the seeded answer set unchanged; staff-edited sets stay |
| 5 | Map crosshair | A solid dot with a white ring and a thin cross, centred on the exact point. The map still pans under a fixed centre (owner, 2026-12-03) |
| 6 | Notification defaults | Email and WhatsApp rows with the defaults are saved when a Customer is made, and a patch saves them for every customer without them. Push gets no row: no row means off (spec 036 Decision 4). The read no longer writes. The senders' answers do not change (Phase 0) |
| 7 | Address types | Address type **Service** is added by a Property Setter on `Address.address_type` (standard options kept). Service = a garden we look after, Billing = where invoices go. A new customer has one Service address with **Preferred Billing Address** ticked |
| 8 | Subscription's address in Desk | The **Service Address** field only offers the party's addresses (`set_query`); the server check of spec 008 stays |
| 9 | Minimum call-out | R100 a visit for weekly and fortnightly (owner, 2026-12-03), in the seed, the defaults patch and dev. Production is a go-live step in spec 038 |
| 10 | Google rating | The Place ID is found with a server-side Places (New) text search with the site's key and stored in `Company.custom_google_place_id` on `evergro.local`. The fake seeded rating is removed; tests that need one set it themselves. If Google refuses, the exact error goes in the decisions file and nothing is shown |
| 11 | Landing numbers | Numbers we cannot back up are removed; the rating stat reads the real Google rating and hides without one. Suburbs are Gauteng ones |
| 12 | Standard with no beds | Standard is shown only when garden beds are drawn; without beds a note says "Draw your garden beds to see Standard" |
| 13 | Headings | Page titles in sentence case ("Your payments", "Active card") |
| 14 | Dates | One style for a visit date: "Tuesday 8 December" |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Address` | Standard | A customer's garden (Service) or invoice address (Billing) | Property Setter adds the option **Service** to `address_type`; the standard types have no word for "a garden we look after" and **Other** says nothing. No new field |
| `Subscription` | Standard | Its `custom_service_address` (spec 008) | None; a `set_query` in the form script |
| `Customer Notification Setting` | Ours (spec 011) | The saved switches | None; rows are now made with the customer |
| `Company` | Standard | `custom_google_place_id` (spec 039) | None; a value on dev |
| `Evergro Portal Settings` | Ours | `weekly_minimum_per_visit`, `fortnightly_minimum_per_visit` | None; R100 |
| `Campaign` | Standard | The seeded questions | None |
| `Route Zone` | Ours | The map's default centre | None |
| `Report` | Standard | **Portal Rollout** gets Sales Manager read; **Waitlist by area** gets the Evergro breadcrumb | None |

## Data

- Property Setter `Address-address_type-options` (fixture): the standard options plus **Service**.
- Patch `portal.patches.move_service_addresses_to_service_type`: an address of type Other that is a subscription's `custom_service_address`, or that the offer made, becomes Service. Billing is never touched. Safe twice.
- Patch `portal.patches.save_notification_defaults`: Email and WhatsApp rows for every customer without them. Safe twice.
- Patch `portal.patches.remove_dog_access_answer`: drops the seeded "There's a dog in the yard" answer. Safe twice.
- Patch `portal.patches.set_call_out_minimum_100`: R100 where the settings still hold the old seeded R250. Safe twice.

## Phases

### Phase 0: check the facts

- Check what `is_message_allowed` answers with no saved row, and that saving the defaults keeps every answer the same.
- List every place that makes an Address for a new customer, and look for a Billing copy.
- Run the Places (New) text search with the site key and record the answer.
- Find why the reviews do not show on a desktop.
- Check: the findings are in Progress.

### Phase 1: Back, iOS zoom and headings

- Build: `getBackTarget` in `config/navigation.ts` used by `PageHeader`; the 16 px rule in `index.css`; sentence-case titles.
- Check automatically: Vitest for `getBackTarget`; Playwright opens `/portal/account/payments/card` fresh, presses Back until the tab bar shows, and ends on `/portal/account`; the same for a property page; a computed font size of 16 px on the login, profile and offer fields at 414 px.
- Check by hand: open the card page directly on a phone width and press Back twice.

### Phase 2: Payments

- Build: the **Add card** button, the R1 text and button on the card check, no empty space above the cards on a phone; fix `payments.spec.ts:171`.
- Check automatically: Playwright for the button and the label; the payments suite.
- Check by hand: Payments at 414, 1280 and 1440 px.

### Phase 3: offer and map

- Build: the dog answer patch, the dot crosshair, Standard only with beds, plan names without the frequency twice, minimum call-out R100.
- Check automatically: backend tests for the patch and the minimum; Vitest for the plan list; the offer flow suite.
- Check by hand: the measure and plan steps at 414 and 1280 px.

### Phase 4: notification defaults

- Build: rows on Customer insert, the patch, a read that does not write.
- Check automatically: backend tests that a new customer has the rows, the patch is safe twice and `is_message_allowed` answers as before.
- Check by hand: a new customer's Email screen shows Save greyed.

### Phase 5: addresses

- Build: the Service type, `set_query`, the offer and sign-up use Service with Preferred Billing Address, the patch, `is_property`, docs.
- Check automatically: backend tests for the sign-up address, the patch and `is_property`.
- Check by hand: a Subscription in Desk only offers the party's addresses.

### Phase 6: the Google rating and the landing page

- Build: the Place ID on dev, the refresh, the seed no longer fakes a rating, the reviews on a desktop, the landing numbers.
- Check automatically: backend tests of the rating; Playwright that the reviews show at 1440 and 1920 px when a rating is cached.
- Check by hand: `/` at 1280, 1440, 1920 and 414 px.

### Phase 7: the rest of the screenshot review

- Build: the side menu fills the height, the referral card reads the real offer, one date style, R1 000,00 on the quote page, Route Zone map centre Johannesburg, Waitlist by area breadcrumb, Portal Rollout read for Sales Manager.
- Check automatically: the related suites.
- Check by hand: each screen at 1280, 1440 and 414 px.

## Tests

- Unit: each bug fix has a test. Revert the fix and confirm the test fails.
- Playwright: Back from a deep link, the 16 px fields, the card check label, the reviews on a desktop.

## Out of scope

- Push, the notification list, skip and reschedule, the sign-up payment choice (specs 042 to 044).
- Changing production; the minimum call-out and the Google place ID on production are spec 038 steps.

## Open questions

None. Decisions taken without the owner are in the decisions file.

## Progress

- 2026-12-03: Spec written.
- 2026-12-03: **Phase 0.** (a) `is_message_allowed` with no row answers the defaults (Push off), and the screen's read inserted a row inside a GET, which Frappe never commits: on dev only 3 Email and 2 WhatsApp rows existed for 177 customers. Saving the same defaults keeps every sender's answer (tested). (b) Only `offer_property.make_property` makes an Address for a new customer (type Other); **Make customer** links that same address; no portal code makes a Billing copy. `frappe_paystack`'s checkout adds a Billing address only when the payer edits their address there (decisions #139). (c) Places (New) text search with the site key answered at once: Evergro Landscapers, 66 HF Verwoerd St, Heidelberg, 4.9 from 25 reviews, place `ChIJOUIX2d5dbqYR9UdPT9uukIo`. (d) The landing shows the reviews at 1440 px when a rating is cached. They were missing whenever the cache was empty: the only rating on dev was the e2e test's made-up one (4.8, 37), with no place ID to refresh it, and `bench clear-cache` empties it too.
- 2026-12-03: **Phase 1 done.** `getBackTarget` (Vitest), `PageHeader` uses it; also honours `?return=` (the card check from a property) without its query. Playwright: three Back journeys at 414 px fail without the fix and pass with it; 16 px on `/login`, Profile and the offer address step. Titles in sentence case in the router, Account, Payments and the docs.
- 2026-12-03: **Phase 2 done.** Payments without a card starts with **Add a card** ("A R1 card check saves it…"); the card page's notice is "Pay R1 to add your card" with three steps naming Paystack's **Pay R 1.00**; `ThumbPage align-top` on Payments removes the empty band. The checkout's own **Add a new card** and **Pay R 1.00** are in `frappe_paystack` (decisions #132). `payments.spec.ts:171` after `home.spec.ts`: rerun with home first; this run also had the dev server drop requests (`ERR_EMPTY_RESPONSE`) during the home tests, and the one-tap test's checkout frame was empty, so the failure could not be told apart from the server. Left open for spec 040's list.
- 2026-12-03: **Phase 3 done.** Dog answer out of the seed and a patch (only untouched sets); R100 minimum in the seed, a patch (old R250 only) and the terms sentence; dev now R100. `MapCrosshair.vue` (portal) and the same SVG in Desk. `getHiddenPackages` leaves Standard off when it costs the same as Essential only because no beds were drawn, with "Draw your garden beds to see Standard."; `getPlanFrequency` drops a frequency the plan name already says.
- 2026-12-03: **Phase 4 done.** Rows on Customer `after_insert`, `save_notification_defaults` patch (dev: 177 Email, 177 WhatsApp), the read never writes. The home checklist still ticks only on a real save (`modified > creation`).
- 2026-12-03: **Phase 5 done.** Property Setter adds **Service**; the offer makes the garden Service and preferred for billing when the lead has none; **Make customer** turns an Other garden into Service and preferred; `move_service_addresses_to_service_type` moved 9 dev addresses (2 Other addresses with no plan and no lead stay). Subscription `set_query` uses Frappe's `address_query`; the spec 008 server check stays.
- 2026-12-03: **Phase 6 done.** Place ID stored on `evergro.local`, real rating cached (4.9, 25 reviews). Changed from the plan: `refresh` also keeps the last good answer in the database so a cache clear no longer hides the reviews (decisions #140). The offer e2e restores the real rating in `finally` and checks the three reviews at 1440 and 1920 px. Landing: invented stats, testimonial and Rondebosch removed; stats are the Google rating, weekly or fortnightly, no contract; nav **Reviews** only with a rating.
- 2026-12-03: **Phase 7 done.** Referral card from the referral settings; visit dates "Thursday 3 December" (year only when not this year); quote page R1 000,00; Route Zone map opens on Johannesburg; Waitlist by area and Properties by zone breadcrumb **Evergro**; Portal Rollout readable by Sales Manager (invite stays System Manager). The short desktop side menu was a full-page screenshot artefact: the menu is fixed to the window (decisions #142). Screens checked in Chromium at 1280, 1440 and 414 px (landing also 1920) in `~/frappe-bench/.claude/walkthrough/2026-12-03-041/`. WebKit cannot start here; the owner should open Payments, the card page, a property's measure step and `/login` on the iPhone.
