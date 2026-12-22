# Staff cancel in Desk ends the visits

Date: 2026-12-22
Status: **Done on dev 2026-12-22** (owner request, 2026-12-22). Follows spec 065, which left Desk cancel as ERPNext's own.

## Problem

When staff cancel a Subscription in Desk, its Upcoming Service Visits stay. The visit generator makes no new ones (it only reads running subscriptions), but the crew still sees visits for a plan that has ended, and the customer's Schedule still lists them. The old customer cancel skipped the visits after the paid month; spec 065 removed it and noted "staff skip those by hand".

## Goal

Cancel in Desk ends the visits for the customer. The month already paid for is served; after it nothing is booked, unless the client wants everything to stop at once.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | When visits end | On cancel, every Upcoming visit dated after the end of the paid period (`plan_access.get_paid_until`) is set to Skipped with the reason "Plan ended". Visits up to and on that day stay |
| 2 | Skip everything now | The Cancel Subscription button in Desk asks a dialog: "Skip all upcoming visits now" (off by default) with the hint "Off: visits up to the end of the month the customer has paid for still happen. On: every upcoming visit is skipped today." On skips every Upcoming visit with the reason "Plan ended" |
| 3 | Which visits | Only status Upcoming. Completed, In progress, Skipped and Rescheduled visits are never touched, so visits the pause already skipped stay as they are and a pause is respected |
| 4 | Through the document | `visit_changes.mark_skipped`, as the pause does, so a waiting request to move the visit closes the usual way. Never deleted (spec 056) |
| 5 | Message to the customer | One message for the cancel, not one per visit: kind `Visit Skipped` (a reminder in the customer's settings) once for the subscription, saying how many visits were skipped and from when. It is sent only when at least one visit was skipped. The Plan Cancelled message stays unused (spec 065) |
| 6 | Idempotent | Cancelling a cancelled subscription is refused by ERPNext. The skip itself only touches Upcoming visits and the message is once per subscription, so running it again skips and sends nothing |
| 7 | Generator | `create_visits_for_subscription` makes no visit for a Cancelled subscription (the Create visits now button too). The daily job already reads running statuses only |
| 8 | Where | `portal/services/plan_end.py`, called from `EvergroSubscription.cancel_subscription(skip_all_visits=0)`. The Desk dialog is in `public/js/subscription.js`, replacing ERPNext's confirm for the Cancel Subscription button |

## Data

No new doctype or field.

## Phases

1. Spec, service, override, generator guard, dialog, tests, docs. Check by test: cancel mid period, cancel with skip all, cancel when paused, cancel twice, visits created later, a customer with no visits. By hand: cancel a QA subscription in Desk, see both choices, then restore the data.

## Tests

`test_plan_end` (new): the six cases above, plus that completed, in progress, skipped and rescheduled visits stay and that one message is sent.

## Out of scope

A customer cancel, refunds for visits after the paid month, ending visits when status is changed by hand in the form, `frappe_paystack`.

## Open questions

- Should staff be able to send a "plan ended" message of their own? Default: no, the one automatic message.

## Progress

- 2026-12-22: spec written. Built: `plan_end.py`, the cancel override with `skip_all_visits`, the Desk dialog, the generator guard, `test_plan_end` (7 cases), docs. Browser check as Administrator on ACC-SUB-2026-00061 (restored afterwards): the dialog shows the checkbox off with its hint; the default cancel skipped the 3 visits after 29 December with reason Plan ended, left the pause skips alone and sent one message. The skip-all path is covered by tests only.
