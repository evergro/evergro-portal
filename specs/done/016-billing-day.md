# Billing day

Date: 2026-11-30
Status: **Done (Phases 0 to 4). Phase 5 is later.** **Phase 5 moved to [spec 037](../037-one-charge-on-the-billing-day.md) (2026-12-02), blocked on a `frappe_paystack` spec.**

## Problem

Each `Subscription` bills on its own cycle, so a customer with several plans owes money on several days of the month (on `evergro.local`, GM2423HF has two plans billed on the 1st and one on the 25th). The customer cannot choose one day to pay everything, and spec 009 left "changing the billing day" out of scope.

## Goal

Every customer has one billing day. All their subscription invoices fall due on that day and the saved card is charged on it. An agent sets the day in Desk; the customer can change it in the portal under Account > Payments, within limits that stop payments being missed.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the day lives | `custom_billing_day` on `Customer`, a Select of 1 to 28 or 31 for the end of the month (blank means none). One owner for the day for all the customer's subscriptions. Select keeps Desk from accepting 29 to 31 with no code |
| 2 | Subscriptions | Not changed. Each keeps its own period and raises its invoice on its own date, as today. Moving subscription dates would rewrite billing data and need part-month invoices (decided with the owner 2026-11-30) |
| 3 | Due date | When a subscription raises a new `Sales Invoice` and the customer has a billing day, the invoice's `due_date` (and its one `payment_schedule` row) is the next billing day on or after the posting date. This overrides `Subscription.days_until_due`. Without a billing day nothing changes |
| 4 | Charging | `frappe_paystack`'s daily collection charges the saved card once the due date has come (`frappe_paystack` spec 005). The portal only sets the due date. `frappe_paystack` never reads `custom_billing_day` |
| 5 | Who sets it first | An agent, in Desk on the Customer form. Desk changes have no limits |
| 6 | Who changes it | The customer, on the Billing date card at the bottom of Account > Payments (the separate screen was removed 2026-11-30), through `update_billing_day(day)` |
| 7 | Limit: days | Changed 2026-11-30 (owner). The customer picks a date from tomorrow onwards on the Payments card, like the mockup, and the day of that date is saved straight away. The 1st to the 28th are those days. The 29th, 30th and 31st all mean the end of the month: the value `31` is stored, and the invoice falls due on the last day of its month (28th, 29th, 30th or 31st). The 1st means the start of the month. 31 is one explicit value, so a Select needs no 29 or 30 and no February case |
| 8 | Limit: open invoices | A change applies only to invoices raised after it. Invoices already raised keep their due date, so a customer cannot push an unpaid invoice later |
| 9 | Limit: overdue | No change while the customer has a submitted invoice with an outstanding amount and a due date before today. "Pay your overdue invoice first, then change your billing date." |
| 10 | Limit: how often | At most one change by the customer every **Billing day change interval** days (Evergro Portal Settings, 30). The date of the last change is `custom_billing_day_changed_on` on `Customer`, set only by `update_billing_day`, so an agent's Desk change does not use up the customer's change |
| 11 | Limit: card | The customer needs a saved card (the one card of spec 009) to choose a day, because the day only matters when the card is charged on it |
| 12 | Wording | The portal calls it **Billing date** (changed 2026-11-30, owner) and shows the next one in words, "15 December 2026". Desk calls it **Billing day** |

| 13 | Combined charge | Later, nice to have: see Phase 5. For now each invoice is its own charge, so three plans are three charges on the same day |
| 14 | No day yet | A customer with no billing day can choose one in the portal under the same limits (card, no overdue invoice). The interval limit does not apply to the first choice, because `custom_billing_day_changed_on` is empty (owner, 2026-11-30) |

## Data

| Item | Kind | Notes |
| :--- | :--- | :--- |
| `Customer.custom_billing_day` | Custom field, Select `\n1\n2…\n28\n31`, label **Billing day** | Fixture. Description: "All subscription invoices fall due on this day of the month. 31 means the last day of the month, whatever its length." |
| `Customer.custom_billing_day_changed_on` | Custom field, Date, read only, label **Billing day changed by customer on** | Fixture. Set by `update_billing_day` only |
| `Evergro Portal Settings.billing_day_change_interval_days` | Int, default 0 (no limit, owner 2026-11-30), label **Billing day change interval (days)** | In the Payments section |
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
- 2026-11-30: Phase 4 done. Guide `docs/guides/choose-your-payment-date.md` with two phone screenshots (light only, as `DOCS.md` says the portal has no dark mode), `docs/reference/api.md` (`get_billing_day`, `update_billing_day`), `ARCHITECTURE.md`, `docs/index.md`, the tree. `specs/data-model.md` was already complete from Phase 1. Statements checked in the running app as the other demo customer. The Phase 1 hand check "card charged on the due date" still waits for `frappe_paystack` spec 005, which is not on local `version-15` yet (checked at the merge).

### Handoff (2026-11-30, after the merge)

Spec 016 is squash merged into local `main` (`4dc025e`), and the card check test fix is on `main` (`285e6e0`, `e5ae386`). Next in lane B: spec 012 Support (`feat/012-support` from `main`), then 011, then 005 Phase 4. Notes for 012: `portal/api/promo.py` does not exist yet, so Phase 2 creates it with `get_public_support` only; `Support` has no type in `types/index.ts` yet and `getSupport` is still a mock read by `SupportView`, `PromoShell`, `PromoLandingView` and `QuoteRequestedView`; `data-model.md` must list `Company.custom_whatsapp`. Gotchas: tests are noisy while other lanes run (deadlocks in `test_checkout_owner`, `test_payments`, `test_card_update`: rerun the module); the whole suite is 286 tests. The Phase 1 hand check of 016 (card charged on the due date) waits for `frappe_paystack` spec 005, still on `feat/005-charge-on-due-date`.
- 2026-11-30: Owner change (branch `fix/016-payment-date-card`). The mockup's date card is back on `PaymentsView` under the list, wired to `update_billing_day`: a picked date saves at once as its day of the month, the 29th to 31st become end of month (`31`), the current setting and the server's reason show under the picker. The Payment date row, `PaymentDateView`, its route and its Select are gone. `next_billing_date` handles the end of month and a day a month lacks; tests for January, February (common and leap) and April. Select options now end `28`, `31`.
- 2026-11-30: Owner decision (branch `fix/016-billing-date-picker`). The card uses the same styled frappe-ui picker as the Profile Birthday, now one shared component `components/AppDatePicker.vue` used by both. It is called **Billing date** (title, aria label, placeholder "Choose your billing date", server messages). The line "Your invoices fall due on ..." is gone: the trigger shows the next billing date in words ("15 December 2026", the last day of the month for end of month, `getNextBillingDate`). Rules unchanged: dates from tomorrow, save on pick, 29th to 31st store 31, the server's reason shows under the picker. Playwright `billing-day.spec.ts` picks from the calendar. Guide screenshots `billing-date-phone-light.webp` and `billing-date-picker-phone-light.webp` replace the old two.
- 2026-11-30 (owner decision, after testing the Billing date card): (1) The picker shows the billing day in words ("1st of the month", "Last day of the month" for the stored 31), not a full date; Profile Birthday keeps its date, through the new `displayText` prop of `AppDatePicker`. (2) The calendar fades only today and past dates; days of the next month that can be picked no longer share the faded look (`index.css`). It opens on the current month, so on the last day of a month the first view is all faded until the next month button is used. (3) No change limit for now: `billing_day_change_interval_days` default is 0, and 0 means no limit (revisit later). Patch `set_no_billing_day_limit` sets 0 only where the value is still the old 30; `evergro.local` and `test-portal.local` read 0. The no-card and overdue limits stay. (4) A limit is a calm stone note under the picker (`data-testid="billing-date-note"`), no longer red or `role="alert"`; a failed save still shows the red error. Tests: Vitest for the wording, backend for 0 and for a positive interval and the patch, Playwright picks twice in a row.
- 2026-12-16: Fix `fix/subscription-billing-day-due-date`. A billing day past the customer's payment terms ("Due on Receipt" from the Customer, its group or the Company) made ERPNext 15 refuse the invoice ("Due / Reference Date cannot be after ..."), so the weekly invoices of two production subscriptions failed on 2026-12-08. `apply_billing_day` now sets `ignore_default_payment_terms_template`, because ERPNext fills the template in again after our hook and checks the due date against it. Test `test_billing_day_beyond_the_customer_payment_terms_still_saves` fails without the line (checked). Review: `TestSubscriptionInvoiceDueDate` left Company terms in place, so two older tests failed on test sites whose Company has Due on Receipt (also on `main`); `setUp` now clears the terms for its customer, group and company (rolled back after the class).
