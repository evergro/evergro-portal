# Home payment alert and ready for visits

Date: 2026-12-22
Status: **Built on the branch, not checked by hand on a site. Not deployed.** MVP plan, sections 2 and 3 (Phase 1 checklist and Phase 3 payment alert).

## Problem

A customer whose card was declined, or whose invoice is overdue, sees nothing on Home. Staff cannot see which running plan is missing something that visits need.

## Goal

Home shows one payment alert with a button to the checkout for that invoice. Staff see, on the Subscription and in one report, what is missing before visits can be made.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the alert lives | Derived on every Home load from submitted `Sales Invoice`, `Paystack Payment Log` and `Payment Entry`. Nothing is stored |
| 2 | Declined or overdue | **Declined** when the newest failed Payment Log of the invoice (or of the invoice it amends, or its Dunnings) is newer than any money on it. Otherwise **overdue** when the due date is before today (site time zone). Never claim a decline without a failed log. "Your card was declined" only when the failed charge was to a saved card |
| 3 | No alert | While a payment is booked but not settled (`Processed`, `Needs Attention`), a link was made or used in the last 60 minutes (frappe_paystack's `LINK_IN_USE_MINUTES`), a draft Payment Entry names the invoice, a payment was booked in the last 60 minutes, credit notes cover what is owed, or unallocated money from the customer covers it |
| 4 | Commercial groups | They pay by EFT: never a declined or card message. Overdue only, with **View invoice** to Transactions, not the card checkout |
| 5 | Several invoices | The alert names how many and opens Transactions, where each unpaid row has its own checkout |
| 6 | One card at a time | Payment alert, then visit hold (069), then skipped or moved notice, open quote, save card (071), birthday. While a payment alert shows, offers are hidden: quote, save card, birthday, referral card, member offer popup, install and push prompts. A held customer's payment alert says the visits are on hold |
| 7 | Ready for visits | The rule is the one `visit_schedule` and Properties by zone already use: Service Address, map pin, route zone, verified drawing, **Create service visits** ticked, and (spec 064) the first payment. One function, `zone_properties.get_missing`, is used by the Subscription form and the report |
| 8 | Which report | **Properties by zone** (spec 034) gets a **Missing for visits** column, the Subscription, and a **Not ready for visits** filter. Running subscriptions with no property, which it did not list, are added. No new report |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Sales Invoice`, `Paystack Payment Log`, `Payment Entry`, `Dunning` | Standard and frappe_paystack | Read only | None |
| `Subscription`, `Address` | Standard | Read only | None |

## Data

`HomeData.paymentAlert`. No field, setting or patch.

## Phases

1. Payment alert: service, Home card, one-card rule, tests, docs. Check: `portal.tests.test_payment_alert`, `homeAlert.test.ts`. By hand: a declined test card on `evergro.local`, then pay it.
2. Ready for visits: report column and filter, Subscription intro. Check: `portal.tests.test_properties_by_zone`. By hand: open a Subscription with no pin.

## Tests

As above.

## Out of scope

Changing frappe_paystack, a stored alert state, emails (they exist), a second report.

## Open questions

1. Opening the checkout and leaving hides the alert for an hour (decision 3). Default: keep, so nobody is asked to pay twice.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: Phases 1 and 2 built. Screenshots (backend calls stubbed in the browser): [declined](assets/073/home-declined-phone.webp), [declined, desktop](assets/073/home-declined-desktop.webp), [two overdue](assets/073/home-overdue-phone.webp), [two overdue, desktop](assets/073/home-overdue-desktop.webp). Known limit: the visit hold card of spec 069 has its own **Pay now**, which can show while a payment is being processed, as before. The Desk intro and report column are not yet checked by hand.
- 2026-12-22: merged `main` (spec 068). A card charge with no answer (`has_unbooked_charge`) also hides the alert, however old. `test-portal.local` migrated from the branch; full suite 1477 tests OK (2 skipped), frontend 346.
