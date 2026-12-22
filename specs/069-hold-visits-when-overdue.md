# Hold visits when an invoice is overdue

Date: 2026-12-22
Status: **Built 2026-12-22, not migrated, not deployed.** Owner decision of 2026-12-22.

## Problem

frappe_paystack tags an overdue customer **Service Paused** and the portal says "your visits are on hold", but nothing holds them: staff and the crew still see the visits.

## Goal

With the switch on, a tagged customer's upcoming visits are not worked: they are off the staff and crew lists, get no "visit tomorrow" reminder, and the customer sees **On hold** with a button to pay. Paying what was overdue ends the hold at once.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where "on hold" lives | Derived: the `Service Paused` tag and the switch. Nothing is copied onto visits, so a tag added or removed by hand in Desk, a visit the daily job makes during a hold and a second property are all covered with no sync |
| 2 | Switch | `Evergro Portal Settings.hold_visits_when_overdue`, **off** by default, so a deploy holds nothing. A missing field reads as off |
| 3 | Who is overdue | frappe_paystack's rule only (`get_customers_to_pause`, its pause days, 14 by default). The portal has no rule of its own |
| 4 | Ending at once | A submitted Payment Entry against an invoice queues a job. When the customer is no longer in `get_customers_to_pause()`, it calls frappe_paystack's `set_pause(customer, False)`. Money booked another way (Journal Entry, credit note, later allocation) waits for frappe_paystack's daily job. No frappe_paystack change is needed |
| 5 | Staff and crew lists | The Service Visit permission query leaves out today's and later Upcoming visits of held customers, so the Desk list, calendar, reports and any app that uses `get_list` do not show them. A visit still opens by name |
| 6 | A day that passes on hold (default for the owner) | The visit stays `Upcoming`. It is not moved, skipped or credited: staff decide. Because the tag goes when the hold ends, this one fact cannot be derived: a nightly job (23:55) adds an Info Comment **Visit on hold** to it, and the portal keeps showing **On hold** |
| 7 | Customer changes | A held visit cannot be skipped or moved by the customer |
| 8 | Two properties | The tag is on the Customer, so every property is held |
| 9 | Paused plan | A pause already marks its visits Skipped. The hold only touches Upcoming visits, so the two do not clash. An overdue pause fee holds too |
| 10 | Words with the switch off | The in-app message says an invoice is overdue and asks for payment. It does not say visits are on hold |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Tag Link`, `Payment Entry`, `Comment` | Standard | The state, the release, the record of a passed day | None |
| `Service Visit` | Ours | Unchanged | None |
| `Evergro Portal Settings` | Ours | The switch | `hold_visits_when_overdue` (Check): no standard setting holds it |
| Report **Visits on hold** | Ours | Who would be held, before the switch goes on | A script report: the Customer list filter shows the tag but not the visits or what is owed |

## Data

One setting. No patch.

## Phases

1. Service, setting, list filter, reminder, portal schedule and home, release, nightly record, report, docs.
   Check: `portal.tests.test_visit_hold`. By hand: open the report, turn the switch on, tag a test customer.

## Tests

`portal.tests.test_visit_hold` and the frontend `visitHold.test.ts`.

## Out of scope

Moving or crediting held visits, a crew app, changing the shipped `Service Paused` email records (see Open questions), frappe_paystack.

## Open questions

1. The shipped Notification and Email Template **Service Paused** (switched off, or sent by hand) still say visits are on hold. Default: keep them off while the switch is off.
2. Held visits still count towards a zone's daily capacity. Default: keep, since the hold can end any day.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: built. The reminder is gated in `customer_notifications.notify`, because every reminder passes through it. Screenshots in `specs/assets/069/` come from the dev server with every backend call stubbed. To prove after a migrate: the setting in the Desk form, the report on the site, the Payment Entry hook and the 23:55 job.
