# Waitlist outside our zones

Date: 2026-12-02
Status: **Done** (Phases 0 to 3, 2026-12-02).

## Problem

A visitor whose pin is outside every Route Zone is told "We do not work in your area yet" on the plan step, before they leave any details, so we lose the person and learn nothing about demand. The office cannot see where people who want us live, so it cannot choose the next zone from data (roadmap: "a zone opens when it fills one crew-day").

## Goal

A visitor outside our zones goes through the same conversation as everyone: questions, measuring, their details. They see the same "working out your price" moment, then a warm message that we do not work in their area yet, that they are on the waitlist, and that we will contact them when we get there. The office sees every waiting person as a CRM Lead with their property on the map, and a report of demand by area, and is told when a new zone covers people who are waiting.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Do not stop early (owner, 2026-12-02) | The zone is checked when the pin is placed, but the visitor is not told. The flow continues: questions, measure, then **details** (the plan step is skipped, because no price is shown), then the working-out moment, then the waitlist screen |
| 2 | The working-out moment | The same `StepShell` with the spinner and three short lines that tick in turn ("Checking your area", "Measuring your lawn", "Working out your price"), at least 1.8 s (`feedback.ts` timings), while `submit_offer_request` runs. Reduced motion shows the lines without animation |
| 3 | The message (owner: warm) | Heading: **We're not in {suburb} yet.** Text: "Thank you, {first name}. Our crews don't work in your area yet, so we can't give you a price today. You're on our waitlist, and we'll contact you as soon as we start near you. We open a new area when enough neighbours join, so sharing helps." Buttons: **Share with a neighbour** (the browser share sheet or WhatsApp with the offer link, as the referral page does) and **Back to the offer**. The Support menu stays in the header. No price, no terms, no packages |
| 4 | What the visitor gives | The same details step without the terms tick: name, phone, email, consent to be contacted (required, POPIA). The terms are the offer's terms of sale; a waitlisted visitor buys nothing. The birthday field is hidden |
| 5 | The lead | A **CRM Lead**, found by phone or email or made new (spec 010 Phase 5 path), source `Offer page`, status **Waitlist**. An existing lead with another status keeps it (an ongoing conversation is never set back) and gets the notes |
| 6 | The Waitlist status | A **CRM Lead Status** record `Waitlist`, type `On Hold`, colour amber, made by a patch only when CRM is installed and the record is missing. A status, not a tag: CRM's list, kanban and filters show statuses, and one field owns the lead's state. Staff move the lead to `New` when its area opens |
| 7 | The property is a real Address | Every offer request (priced, quote and waitlist) saves the visitor's property as a standard **Address** linked to the CRM Lead (Address `links`: `CRM Lead`), with line 1, city, postal code, the pin and the drawn shapes. The areas are worked out on save as for any Address (spec 019). Structured data gives the report, the map and, later, sign-up (spec 029) a property that already exists. The note keeps the human-readable story |
| 8 | Duplicates | A second request from the same lead with the same address line 1 and postal code updates that Address's pin and shapes (only while not **Verified by staff**); a different address adds a second Address |
| 9 | No Google cost for waiting people | The front image job (spec 023) runs only for an Address linked to a Customer. A lead's Address gets no Street View call |
| 10 | Demand by area | A Script Report **Waitlist by area** (module Evergro): one row for each postal code and suburb with waiting leads: number of leads, total lawn m², the newest request date, and the monthly value at today's prices (the sliced engine, Essential weekly, as an estimate). Filters: from date, status. Staff open the leads from it |
| 11 | When a zone opens | Saving a Route Zone (new, or a changed boundary, or switched active) counts the Waitlist leads whose Address pin is now inside it and makes one ToDo for the **Quote follow-up agent**: "12 people on the waitlist are inside {zone}. Contact them." with a link to the CRM Lead list filtered on those names. It never changes a lead or sends a message by itself |
| 12 | A pin with no zone yet anywhere | When no Route Zone exists, every visitor is waitlisted. The setup guide (spec 031) puts zones first so this does not happen by accident |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `CRM Lead` | Standard (Frappe CRM) | The waiting person | None |
| `CRM Lead Status` | Standard (Frappe CRM) | `Waitlist` | New **record** `Waitlist` (type On Hold). A tag was considered (`Tag`, `_user_tags`): CRM's screens do not filter or group by tags, and a tag next to a status gives two owners of one state |
| `CRM Lead Source` | Standard | `Offer page` (made on demand, spec 025) | None |
| `FCRM Note` | Standard | The visitor's story: answers, areas, consent | None |
| `Address` | Standard (with spec 019 fields) | The property, linked to the CRM Lead through the standard `links` table | None. `Lead`-style address fields on CRM Lead were considered: CRM Lead has no address fields (production has a hand-made `custom_address` Data field, not used by the portal) and a text field cannot hold a pin or shapes |
| `Route Zone` | Ours (spec 021) | Decides served or waitlisted; its save counts the people waiting inside | None |
| `ToDo` | Standard | Tells the agent a zone covers waiting people | None |
| `Report` | Standard | **Waitlist by area**, a Script Report shipped in the app | New report record |

## Data

Patch `make_waitlist_lead_status` (only with CRM installed; safe to run twice). Report `portal/evergro/report/waitlist_by_area/`. No new field. API: `submit_offer_request` accepts a request without a package or terms when the pin is outside every zone and returns `{outcome: "waitlist", suburb}`; it refuses a waitlist request inside a zone. `get_offer_quote` is not called for an unserved pin.

## Phases

### Phase 0: facts

- On `evergro.local`: an `Address` with a `links` row to a `CRM Lead` saves and shows on the lead in Desk; the `CRM Lead Status` type options include `On Hold` (they do on CRM 1.92: Open, Ongoing, On Hold, Won, Lost); CRM's own code does not delete or re-link such an Address when the lead is converted to a Deal. Record the results here.
- Check by hand: the results are in Progress.

### Phase 1: the waitlist request and the lead

- Build: the status patch, the Address linked to the CRM Lead (Decisions 7 to 9, for every outcome), the waitlist branch of `submit_offer_request`, front image only for customers.
- Check automatically: an unserved pin makes a CRM Lead with status Waitlist, source Offer page, a note with the answers and areas, and an Address with the pin, shapes and areas; the same visitor again updates the Address and adds a note, not a second lead; an existing `Contacted` lead stays Contacted; a served pin cannot be waitlisted; consent is required; no terms are needed; a lead's Address queues no front image; the patch twice leaves one status; without CRM the patch does nothing.
- Check by hand: curl the method as a guest with a pin far outside the demo zone; open the lead in `/crm` and the Address in Desk.

### Phase 2: the screens

- Build: the flow skips the plan for an unserved pin (the zone check comes back with the measure step), the details step without terms and birthday, the working-out moment, the waitlist screen (Decision 3).
- Check automatically: Vitest for the step order of served and unserved pins; Playwright: a pin outside every zone goes questions, measure, details, the working-out lines, the message with the suburb, and no price is ever on screen.
- Check by hand: WebKit at 414 px and a laptop; screenshots `offer-waitlist-phone-light.webp` and `offer-working-out-phone-light.webp`; the guide `docs/guides/see-the-waitlist.md` (staff: where waiting people are, what to do when a zone opens).

### Phase 3: demand by area and the zone alert

- Build: the report (Decision 10), the Route Zone save count and ToDo (Decision 11).
- Check automatically: three leads in two postal codes give two rows with the right counts and m²; a converted lead is left out by the default status filter; drawing a zone over two waiting pins makes one ToDo naming 2, saving it again unchanged makes none; no agent set writes an Error Log, as spec 020.
- Check by hand: the report in Desk, then draw a zone over a waiting pin and see the ToDo.

## Tests

`portal/tests/test_offer_waitlist.py`, `test_waitlist_report.py`; Vitest for the flow order; `frontend/e2e/offer-waitlist.spec.ts`.

## Out of scope

- Messages to waiting people (the agent phones or WhatsApps them; a campaign email to the Waitlist is spec 024's Email Campaign, by hand).
- A public map of where we work.
- Opening a zone automatically from demand.

## Open questions

None blocking. Decisions 4 (no terms for the waitlist) and 10 (Essential weekly as the estimate) are assumed.

## Progress

- 2026-12-02: Spec written from the owner's notes of 2026-12-02 (item 7).
- 2026-12-02, Phase 0 (facts on `evergro.local`, CRM 1.92.0): an `Address` with a `links` row to a `CRM Lead` saves (made and deleted again by `bench execute`); its name follows ERPNext's `<title>-<type>` because `naming.name_address` only names Customer addresses. It does **not** show on the lead's Desk form or in `/crm`: CRM Lead has no address fields and no connections for Address, so staff find it from Desk > **Address** filtered on the link (the report of Phase 3 and the guide say so). `CRM Lead Status.type` options are Open, Ongoing, On Hold, Won, Lost; dev has New, Contacted, Nurture, Qualified, Converted, Unqualified, Junk and no Waitlist. CRM's `convert_to_deal` makes a Contact, an Organization and the Deal and marks the lead Qualified and converted; it never reads, deletes or re-links an Address, and it refuses only a lead whose status type is Lost, so a Waitlist (On Hold) lead converts. The Address `on_update` hook `front_image.queue_front_image` queues a Street View call for every Address with a location and the site key, which is why Decision 9 is needed.
- 2026-12-02, Phase 1 (the request and the lead): `portal/services/offer_property.py` owns the Waitlist status (`make_waitlist_status`, run by the patch `make_waitlist_lead_status`), the lead's status change and the property Address. `submit_offer_request` decides served or waitlisted from the pin on the server (the browser never says "waitlist"), needs no terms and no package for a waitlisted pin, keeps consent required, still checks the drawing (a lawn is needed, so the note and the Address have the areas) and the running campaign, and returns `{outcome: "waitlist", suburb}`. Every request, priced, quote or waitlist, now saves an Address (type Other, line 1, suburb as line 2, city, postal code, South Africa, the pin and the shapes) linked to the lead; the same lead with the same line 1 and postal code updates its pin and shapes unless **Verified by staff**. The front image job now skips any Address without a Customer link. Changed from the plan: a lead whose status is of type **Open** (New) also moves to Waitlist, not only a new lead; found by hand when a dev lead with the same phone kept New, which would hide the person from the waitlist report. Decision 54 of 2026-12-02. Tests: `test_offer_waitlist` (11), `test_offer_api` (33), `test_front_image` (10, one new: a lead's Address queues nothing; the others now link their Address to a Customer), `test_offer_flow`, `test_refer_friend` pass. By hand: a guest POST to `submit_offer_request` with a pin near Hartbeespoort answered `{"outcome":"waitlist","suburb":"Hartbeespoort"}` and made a CRM Lead with status Waitlist, source Offer page, and an Address with the pin and 401 m² of lawn.
- 2026-12-02, Phase 2 (screens): the measure step's **Save** now calls `check_service_area` (while "Got it…" shows) and goes to the plan for a served pin, straight to the details for an unserved one (`getStepAfterMeasure`; the plan also sends a waitlisted pin on, and a quote that comes back waitlisted after a zone change). The details step hides the terms tick and the birthday for a waitlisted pin, goes back to the measure step, and on **Send** shows the new `WorkingOut` moment (three lines, at least 1.8 s, `feedback.ts` timings) in place of the form; an error brings the form back with the message. The new route `/offer/<slug>/waitlist` (`WaitlistView.vue`) shows Decision 3's words, **Share with a neighbour** (share sheet, else WhatsApp, `waitlist.ts`) and **Back to the offer**, with the Support menu in the header through a new `actions` slot of `StepShell`. The plan's old waitlist block and the done page's waitlist text were deleted. Changed from the plan: the details heading stays "Where do we send your offer?" for everyone, so the visitor is not told before the working-out moment (Decision 1). Tests: Vitest `waitlist.test.ts` (step order both ways, share fallback and cancel), all Vitest pass, typecheck passes; Playwright `offer-waitlist.spec.ts` (a far pin goes measure, details without terms or birthday, the working-out lines, the waitlist with the suburb and first name, no price request and no rand amount on screen, back to the offer; a pin in a zone still reaches the plan) and `offer-flow.spec.ts` (its old waitlist test removed) pass. Walked by hand in Chromium through the real measure step on the Spring special at 1280 and 414 px, out of zone (to the waitlist) and in zone (plan, details with terms, done). WebKit cannot start here; the owner should check the waitlist screen and the details step on the iPhone. Screenshots `offer-working-out-phone-*` and `offer-waitlist-phone-*` (light and dark) and the guide `docs/guides/see-the-waitlist.md`.
- 2026-12-02, Phase 3 (demand by area and the zone alert): `portal/services/waitlist.py` reads every Address linked to a CRM Lead (one query through `Dynamic Link`), groups it by postal code and suburb for the Script Report **Waitlist by area** (`portal/evergro/report/waitlist_by_area/`, filters From date and Status, default Waitlist; columns postal code, suburb, leads, lawn m², newest request, monthly value as Essential weekly at today's Price List, and an **Open** link to the CRM Lead list filtered on those names), and alerts on `RouteZone.on_update`: a new zone, a changed boundary or a zone switched on, with Waitlist pins inside, gives the **Quote follow-up agent** one ToDo on the zone ("2 people on the waitlist are inside {zone}. Contact them." and **Open the leads**); no agent writes an Error Log "Waitlist in a zone has no agent". Decisions taken: the report is open to Sales User, Sales Manager and System Manager (the roles that work leads and zones); "newest request" is the Address's last save, which every request touches; a lawn we quote by hand adds R0 to the estimate; the ToDo says "1 person … is" for one lead (found in the hand check, where it read "1 people"). Tests: `test_waitlist_report` (5: two postal codes give two rows with counts, m² and value; the default status leaves out a Qualified lead and an empty status shows it; a zone over two of three pins makes one ToDo naming 2 and an unchanged save none; switching a zone on counts; no agent logs), with `test_offer_waitlist`, `test_route_zones`, `test_offer_api`, `test_offer_flow`, `test_front_image` and `test_walkthrough_seed`. By hand on `evergro.local` as `walkthrough-staff@example.com`: the report shows the three waiting test leads; a zone drawn over the Hartbeespoort pin gave the Error Log with no agent set, then, with the agent set for the check, one ToDo whose link opened the CRM Lead list with that one lead (the zone, ToDo, Error Log and session were deleted again and the agent setting left empty as found). Screenshot `waitlist-by-area-report-light.webp` (Desk, light only, like the other Desk images). The guide `see-the-waitlist.md` has both sections.
