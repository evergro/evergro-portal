# Billing day

Date: 2026-11-30
Status: **In progress (Phases 0 to 3 done).**

## Problem

Each `Subscription` bills on its own cycle, so a customer with several plans owes money on several days of the month (on `evergro.local`, GM2423HF has two plans billed on the 1st and one on the 25th). The customer cannot choose one day to pay everything, and spec 009 left "changing the billing day" out of scope.

## Goal

Every customer has one billing day. All their subscription invoices fall due on that day and the saved card is charged on it. An agent sets the day in Desk; the customer can change it in the portal under Account > Payments, within limits that stop payments being missed.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the day lives | `custom_billing_day` on `Customer`, a Select of 1 to 28 (blank means none). One owner for the day for all the customer's subscriptions. Select keeps Desk from accepting 29 to 31 with no code |
| 2 | Subscriptions | Not changed. Each keeps its own period and raises its invoice on its own date, as today. Moving subscription dates would rewrite billing data and need part-month invoices (decided with the owner 2026-11-30) |
| 3 | Due date | When a subscription raises a new `Sales Invoice` and the customer has a billing day, the invoice's `due_date` (and its one `payment_schedule` row) is the next billing day on or after the posting date. This overrides `Subscription.days_until_due`. Without a billing day nothing changes |
| 4 | Charging | `frappe_paystack`'s daily collection charges the saved card once the due date has come (`frappe_paystack` spec 005). The portal only sets the due date. `frappe_paystack` never reads `custom_billing_day` |
| 5 | Who sets it first | An agent, in Desk on the Customer form. Desk changes have no limits |
| 6 | Who changes it | The customer, on a payment date screen under Account > Payments, through `update_billing_day(day)` |
| 7 | Limit: days | 1 to 28 only, so every month has the day |
| 8 | Limit: open invoices | A change applies only to invoices raised after it. Invoices already raised keep their due date, so a customer cannot push an unpaid invoice later |
| 9 | Limit: overdue | No change while the customer has a submitted invoice with an outstanding amount and a due date before today. "Pay your overdue invoice first, then change your payment date." |
| 10 | Limit: how often | At most one change by the customer every **Billing day change interval** days (Evergro Portal Settings, 30). The date of the last change is `custom_billing_day_changed_on` on `Customer`, set only by `update_billing_day`, so an agent's Desk change does not use up the customer's change |
| 11 | Limit: card | The customer needs a saved card (the one card of spec 009) to choose a day, because the day only matters when the card is charged on it |
| 12 | Wording | The portal calls it **Payment date**: "The 25th of every month". Desk calls it **Billing day** |

| 13 | Combined charge | Later, nice to have: see Phase 5. For now each invoice is its own charge, so three plans are three charges on the same day |
| 14 | No day yet | A customer with no billing day can choose one in the portal under the same limits (card, no overdue invoice). The interval limit does not apply to the first choice, because `custom_billing_day_changed_on` is empty (owner, 2026-11-30) |

## Data

| Item | Kind | Notes |
| :--- | :--- | :--- |
| `Customer.custom_billing_day` | Custom field, Select `\n1\n2…\n28`, label **Billing day** | Fixture. Description: "All subscription invoices fall due on this day of the month." |
| `Customer.custom_billing_day_changed_on` | Custom field, Date, read only, label **Billing day changed by customer on** | Fixture. Set by `update_billing_day` only |
| `Evergro Portal Settings.billing_day_change_interval_days` | Int, default 30, label **Billing day change interval (days)** | In the Payments section |
| `Sales Invoice.due_date`, `payment_schedule` | Standard | Written once, before the invoice is first saved |

Both custom fields and the setting are added to `specs/data-model.md` with the reason: ERPNext has no per-customer billing day (Payment Terms set a number of days after the invoice, not a day of the month).

API, in `portal.api.portal`, shapes in `src/types/index.ts`:

- `get_billing_day() -> BillingDay`: `{ day: number | null, canChange: boolean, reason: string | null, nextChangeOn: string | null }`. `reason` is the plain-English sentence when `canChange` is false (no card, overdue invoice, changed too recently).
- `update_billing_day(day: number) -> BillingDay`: checks every limit on the server again, saves the day and `custom_billing_day_changed_on = today`.

The logic lives in a service, `portal/services/billing_day.py` (next billing day, the limits, setting the due date). The hook only calls it.

## Phases

### Phase 0: check the facts

On `evergro.local` record in Progress:

- Whether ERPNext v15 keeps a `due_date` set in `before_validate` on a new `Sales Invoice`, with and without the `payment_schedule` row `Subscription.create_invoice` adds when `days_until_due` is set, and which validation (`validate_due_date`, the payment schedule total) complains otherwise.
- Which hook point sees the invoice before ERPNext builds its payment schedule (`before_validate` is the plan).
- That `frappe_paystack` spec 005 is merged, or note that the hand check of Phase 1 needs it.
- The billing days the 17 production customers use today is a question for the owner, not the agent (no production access without asking).

### Phase 1: an agent sets the day and invoices fall due on it

Build: the two custom fields (fixtures), `portal/services/billing_day.py` with `next_billing_date(posting_date, day)` and `apply_billing_day(invoice)`, and a `Sales Invoice` `before_validate` doc event that calls it for a new invoice with `subscription` set.

Check automatically (`portal/tests/test_billing_day.py`):

- `next_billing_date`: posting the 1st with day 25 gives the 25th; posting the 25th gives the 25th; posting the 26th gives the 25th of next month; posting 31 January with day 28 gives 28 February.
- A subscription invoice for a customer with day 25 is due on the 25th, with one payment schedule row of 100% on that date, also when the subscription has `days_until_due`.
- A customer without a day: the due date is what ERPNext sets today.
- An invoice without `subscription` is not touched.
- Saving an existing invoice again does not move its due date (Decision 8).

Check by hand: set **Billing day** 25 on a test customer in Desk, run the subscription's invoice job (`process` on the subscription), open the new invoice: due on the 25th.

### Phase 2: the customer sees their payment date

Build: `get_billing_day`, the `BillingDay` type, a composable `src/data/useBillingDay.ts`, and a **Payment date** row on `PaymentsView` ("The 25th of every month", or "When each invoice is made" when no day is set) linking to the screen of Phase 3 (the row only, the link comes in Phase 3).

Check automatically: backend tests for the shape, no day, and that another customer's day is never returned (the customer comes from the session). Playwright: the row shows the day set in Desk.

Check by hand: in the portal as the test customer, Account > Payments shows the day.

### Phase 3: the customer changes it within the limits

Build: `update_billing_day`, the setting `billing_day_change_interval_days`, and the screen `/portal/account/payments/payment-date` (title "Payment date"): a frappe-ui `Select` of 1 to 28, **Save**, the helper line "Invoices made from now on are due on this day. Invoices you already have keep their date.", and the `reason` in place of **Save** when the customer cannot change it.

Check automatically: backend tests for each limit (29 refused, no card refused, overdue invoice refused, a second change inside the interval refused with the date it is allowed again, a Desk change does not set `custom_billing_day_changed_on`), and that an open invoice keeps its due date after a change. Playwright: change the day, see the new day on Account > Payments; a refused change shows the reason.

Check by hand: change the day in the portal, then raise an invoice: due on the new day. Try again the same day: refused with the next allowed date.

### Phase 4: docs

Build: `docs/` guide page for the payment date (customer and agent view), screenshots `payment-date-light.webp` and `payment-date-dark.webp`, `ARCHITECTURE.md` (the service and the hook), `specs/data-model.md`, and the tree (`python3 scripts/generate_tree.py --write`).

Check: every statement checked against the running app.

### Phase 5 (later, nice to have): one charge for everything due on the day

Not built with this spec. When the owner asks: a customer with several invoices due on their billing day is charged once for the total, and one Payment Entry allocates it across the invoices. It needs `frappe_paystack` to let one Payment Log cover several invoices (today a log links one document), so it starts with a `frappe_paystack` spec.

## Tests

- Backend: `portal/tests/test_billing_day.py`.
- Frontend unit: the payment date wording ("The 1st", "The 22nd", "The 23rd") in Vitest.
- Playwright: `e2e/billing-day.spec.ts`.
- `ruff check`, `ruff format`, `npm run typecheck`.

## Out of scope

- Moving the dates of a `Subscription` or making part-month invoices.
- Changing the due date of invoices already raised (staff can do it in Desk).
- One combined charge (Phase 5, later).
- Telling the customer a charge was declined.
- A billing day for `Sales Order` promo services (spec 013 charges those on the day of service).

## Open questions

1. Answered by the owner 2026-11-30: a customer whose agent has not set a day can choose one in the portal, with a saved card and no overdue invoice (Decision 14).
2. Production: which billing day should each of the 17 customers get? The agent sets them in Desk after Phase 1 is live.

## Progress

- 2026-11-30: Spec written with the owner. Decided: one billing day per customer on `Customer`, subscriptions unchanged, an agent sets it first and the customer may change it in the portal, the five limits (Decisions 7 to 11), `frappe_paystack`'s daily collection charges on the due date (`frappe_paystack` spec 005), and a combined charge later as a nice to have (Phase 5). Must not reach production before `frappe_paystack` spec 005.
- 2026-11-30: Phase 0 on `evergro.local` (ERPNext 15.127). `before_validate` on a new `Sales Invoice` runs before `validate`, so `due_date` and the `payment_schedule` set there survive `set_payment_schedule` (it only builds a row when none exists, and fills the amount from `invoice_portion`) and `validate_due_date`. The hook replaces any row `Subscription.create_invoice` added for `days_until_due` with one row of 100%. `frappe_paystack` spec 005 is not merged into `version-15` yet (branch `feat/005-charge-on-due-date`), so the Phase 1 hand check "card charged on the due date" waits for it. Production days: still the owner's question.
- 2026-11-30: Phase 1 done. Fixtures `Customer-custom_billing_day` and `Customer-custom_billing_day_changed_on` (hand-appended to `custom_field.json`, because `export-fixtures` reorders the whole file), `portal/services/billing_day.py`, `Sales Invoice` `before_validate` hook, `portal/tests/test_billing_day.py` (10 tests, pass). Tests set Subscription Settings `prorate` to 0 because ERPNext's pro rata makes a negative total for a period in the future. Hand check done through the same `create_invoice` call the subscription job makes.
- 2026-11-30: Phase 2 done. `get_billing_day` (with the limits of Decisions 9 to 11, so `canChange` and `reason` are real from now), the `billing_day_change_interval_days` setting (added here because the limit needs it, not in Phase 3), `BillingDay` type and `keys.json`, `useBillingDay` with the "The 25th of every month" wording, and the **Payment date** row on `PaymentsView`. The row replaces the mockup's date picker and shows the day; it links in Phase 3. `ListRow` got an optional `description`. Playwright `e2e/billing-day.spec.ts` sets the day through `portal.tests.e2e_seed.set_billing_day` (bench execute), because the E2E staff login cannot write a Customer on `evergro.local` (`has_permission` is false for Customer write even with System Manager; not looked into). Tests: 9 backend, 3 Vitest, 2 Playwright pass.
- 2026-11-30: Phase 3 done. `update_billing_day` (service and API), screen `/portal/account/payments/payment-date` (`PaymentDateView.vue`, frappe-ui `Select`), the **Payment date** row links to it, `useUpdateBillingDay`. 17 backend tests in `test_billing_day_api.py`, 99 Vitest, typecheck clean. Playwright changes the day as the other demo customer (`give_card_and_clear_billing_day` in `e2e_seed.py`) and sees the second change refused with the date. Changed from plan: no Playwright for the overdue refusal, because the schedule demo customer's overdue invoice is paid by earlier hand checks, so the state is not reliable; the backend tests cover each limit.

### Handoff (2026-11-30)

Branch `feat/016-billing-day`, last commit is the Phase 2 one (`git log -1`). Next is **Phase 3**, then Phase 4, then merge (squash) into local `main`. Already done for it: the `billing_day_change_interval_days` setting, and the limit logic in `portal/services/billing_day.py` (`get_block_reason`, `get_next_change_date`, `get_billing_day_state`) with its tests in `portal/tests/test_billing_day_api.py`. Left for Phase 3: `update_billing_day(day)` in the service and `portal.api.portal` (POST; check 1 to 28, call `get_block_reason`, set `custom_billing_day` and `custom_billing_day_changed_on = today`, return the new state; a Desk change must not set the changed-on date), backend tests for it, the screen `/portal/account/payments/payment-date` (route in `frontend/src/router/index.ts` with `deeper("Payment date")`, frappe-ui `Select`, helper text, `reason` instead of Save), the link from the **Payment date** row (`ListRow` `to`), a Vitest for the composable's update resource, and Playwright for change and refusal. The E2E demo customer (`E2E Schedule Customer`) has an overdue demo invoice, so it is refused; for the success path add a seed function to `portal/tests/e2e_seed.py` that gives a customer a card and no overdue invoice (the file already has `set_billing_day`). Phase 1 hand check "card charged on the due date" still waits for `frappe_paystack` spec 005 (branch `feat/005-charge-on-due-date`, not on `version-15` at 18:45).

Gotchas learned:

- Tests that create a subscription invoice must set Subscription Settings `prorate` to 0 (see `test_billing_day.py`).
- Tests run at the same time as the other lanes, so a `QueryDeadlockError` is noise: run the module again.
- Baseline before any change (266 backend tests): 1 failure, `portal.tests.test_card_update.TestStartCardUpdate.test_the_page_shows_a_card_check_and_no_saved_card` (`data["lines"][0]["description"]` is empty, not "comes off your next invoice"; it fails alone too, so it is not noise, and it looks like a `frappe_paystack` change to the card check page; not investigated), and 6 deadlock errors in the full run that did not repeat. Vitest 95 pass, typecheck clean. After Phase 2: Vitest 98 pass.
- `export-fixtures` reorders `custom_field.json`, so append new fixture entries by hand (as done for the two Customer fields).
- Playwright logins come from `~/.config/evergro/e2e.env` (loaded by `playwright.config.ts`); run `npx playwright test e2e/<file>` in `frontend/` after `flock ~/frappe-bench/.claude/bench.lock bench build --app portal`. The E2E staff user cannot write a Customer, so tests set Customer data through `bench execute portal.tests.e2e_seed...`.
- Screenshots (Phase 4) per the lane brief: 1280x900 at scale 2, `scripts/to_webp.py`. Spec 012, spec 011 and spec 005 Phase 4 are not started. Fix 1 (the `postinstall`) is merged into `main` (`4fce623`).
