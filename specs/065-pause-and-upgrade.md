# Pause and upgrade, no customer cancel

Date: 2026-12-22
Status: **Done on dev 2026-12-22** (owner request, 2026-12-22). Replaces the Cancel plan and Change plan screens of spec 061 Phase 6.

## Problem

The owner saw an "Internal Server Error" on Skip a visit, Ask to move a visit and Cancel plan. A customer who cancels or changes a plan on their own cuts the contact we need to keep them. The plan card offers three plan actions (Pause, Change plan, Cancel plan) and a downgrade is one tap away.

Root cause of the errors (checked on a fresh server on port 8002 as `qa-existing@example.com`, 2026-12-22): the three actions answer correctly. Two things hid or caused the failures. The long-running `:8000` dev server has a dead stdout pipe that turns every error on a write action into a blank Internal Server Error. And until 09:20 on 2026-12-22 the Customer field `custom_sign_up_unpaid` (spec 064) was missing from the database, so every portal call failed with `Unknown column` (30 Error Log rows). No code bug is left in skip, move or cancel.

## Goal

A customer can pause the plan and upgrade yard maintenance by themselves. To stop the plan they call or WhatsApp us. Downgrade and cancel go through a person.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Cancel | Removed for customers: screen, route, API, reasons list use, tests, docs. Staff still cancel in Desk (the Subscription's own `cancel_at_period_end` and Cancel button). Where Cancel was, the plan card says "To stop your plan, call or WhatsApp us" with the Support links from `get_support` |
| 2 | Change plan | Replaced by **Upgrade**. The Change screen, its three endpoints and `ChangeView` go. The pending-change mechanism (`custom_pending_change`, daily `apply_due_changes`, `skip_visits_from`) stays: an accepted upgrade uses it, so billing and visits switch on the next period start, as for Change plan |
| 3 | Who can upgrade | Only a plan with a package line (yard maintenance, `offer_subscription.is_package`), not ending, with no change waiting, on a verified property, with at least one dearer package to offer. Add-on-only and hand-made plans never see Upgrade |
| 4 | How | **Upgrade** asks the server for a Quotation of the property with only the options that cost more a month than today's plan, makes it and returns its `/quote/<name>?key=<key>` link. The page is the existing quote page (spec 035, plan pills of spec 061 Decision 1). Pricing is `property_quotation.get_choice_lines`, with a minimum price. One open upgrade quote is reused |
| 5 | Accepting | Accepting a quote with a package line for a property that already has a running package plan changes that plan from the next period start (`plan_change`), never a second Subscription. No deposit |
| 6 | Downgrade | Out. Customers who want less phone or WhatsApp us |
| 7 | Pause rule owner | `plan_pause.is_paused_on` is the one rule. `visit_schedule.get_visit_dates` (daily job, plan change, sign-up, zone change, resume) reads it, and `plan_pause.skip_visits_in_pause` skips the visits that exist when the pause is made. Visits are marked Skipped, never deleted (spec 056). Nothing new is built unless a test finds a gap |
| 8 | Pause dates and price | Unchanged from spec 061 Decisions 27 and 31: the pause starts when the paid month ends, runs 1 to 3 months, costs the flat `pause_fee_per_month` a month, taken from the card on the billing day. The pause screen already says so in plain words |

## Data

No new doctype or field. An upgrade quote is an ordinary Quotation (`quotation_to` Customer, `shipping_address_name` the property, plan options in `custom_choice_group`). The quote is the one open Quotation of the customer for that address that offers only dearer plans; it is found by comparing the options, not by a new field.

## Phases

1. **Cancel out.** Remove `plan_cancel`, its API, `CancelView`, route, tests and docs. Show the Support line. Check: `test_plan_self_service` without cancel, `test_api_guard`, vitest, typecheck; by hand the plan card at 414 px.
2. **Pause proof.** Tests for visits made before the pause, made during it, resume after the end, a shorter pause and a pause cancelled early. Fix any gap.
3. **Upgrade.** `get_upgrade_link`, eligibility, the quote with dearer options, accept changes the plan. Remove the Change plan screen and API. Check: unit tests for eligibility, link, ownership, other customers; by hand the upgrade opens the quote page.
4. **UI and docs.** Pause and Upgrade side by side. Guide renamed to `pause-or-upgrade-your-plan.md`, links fixed, screenshots.
5. **Browser check** as the QA existing customer and a new customer.

## Tests

Backend: `test_plan_self_service`, `test_plan_upgrade` (new), `test_visit_schedule` pause cases, `test_api_guard`. Frontend: vitest, typecheck. Browser: Chromium at 414 px and 1280 px.

## Out of scope

Downgrade, a new cancel flow, changing the pause start rule, add-on upgrades, `evergro_whatsapp` and `frappe_paystack`.

## Open questions

- Staff cancel in Desk with the Subscription's own Cancel. The Plan Cancelled customer message (`send_cancelled`) went with the customer flow; a staff cancel sends none. Safer default: none. Say if you want it.
- The Notification type "Plan Cancelled" and the setting `cancellation_reasons` stay in the data (a Single field and a Notification Type). They are unused after this spec. Not removed because removing a setting field rewrites site data.
- Staff cancel in Desk with the Subscription's own Cancel, which no longer skips visits already made after the paid month (the customer flow did). The generator makes no new ones. Safer default: staff skip those by hand.
- The quote page of an upgrade still says "First payment" and "Nothing to pay today", the wording of a new plan. Safer default: left as is, the accepted message says when the new plan starts.
- A pause starts when the paid month ends (spec 061 Decision 27), so visits before that date are not skipped. The owner's words "skip all upcoming visits until the pause ends" are read inside that rule.

## Progress

- 2026-12-22: spec written. Root cause found (see Problem).
- 2026-12-22: Phase 1 (cancel removed, Support line, `277e261`), Phase 2 (five pause tests, no gap found in the visit rule), Phase 3 (`plan_upgrade.py`, `get_upgrade_link`, `canUpgrade`, accepting changes the running plan, Change plan screen and APIs removed), Phase 4 (plan card, guide renamed `pause-or-upgrade-your-plan.md`, screenshots), Phase 5 browser check as `qa-existing@example.com` on port 8002: Upgrade opens the quote with only Premium, accept says the new plan starts 30 December, pause skipped the visits, cancel pause, skip a visit and ask to move all answered 200 with no console error, 4xx or Error Log row. The Playwright specs `plan-self-service` were updated but not run (they need `E2E_PLAN_PASSWORD`). Not done: a browser run as a brand-new customer (pay-before-portal, spec 064, locks them until the first payment, so they have no plan to pause or upgrade). Changed from plan: the Upgrade quote list is every plan dearer than today's package at both frequencies, so Premium every 2 weeks can upgrade to Premium weekly.
