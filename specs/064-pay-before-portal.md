# Pay before the portal

Date: 2026-12-22
Status: **Draft.** Written by the portal lane agent from the owner's confirmed item 13f (order.md, 2026-12-21). Phase 1 is built on `feat/064-pay-before-portal`. Not deployed.

## Problem

A person who signs up on an offer page gets a login, a subscription and a first visit date, and sees the whole portal, before they have paid anything. Someone who never pays still holds a visit slot, and the office has to chase them by hand.

## Goal

A new offer or area-open sign-up sees only a **Finish your sign-up** screen until the R1 card check, the first month or the year is paid. The server enforces it, not the screen. No visit happens before payment. A reminder goes after 1 day and the sign-up is cancelled after 3. Existing and invited customers are never locked.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Who is locked | Only a customer made by `offer_sign_up.make_records` (the offer page, and the area-open sign-up that uses the same service). Everyone else has no flag, so they are never locked |
| 2 | Where the state lives | One custom Check on `Customer`, `custom_sign_up_unpaid`, read only. It is set in `make_records` in the same transaction as the Customer and cleared on payment. No second state is kept anywhere (one owner) |
| 3 | What "paid" means | Spec 043's three choices: the R1 card check (`service_day`) saved the card, or the first invoice (`month`, `year`) is paid. The first of these clears the flag |
| 4 | Server enforcement | `customer.get_customer_for_session` stays as it is. Every `portal.api.portal` method except the few the Finish screen needs refuses with `SignUpUnpaid` while the active customer has the flag. The allowed methods are listed in one tuple |
| 5 | The screen | A locked customer sees one screen at `/portal/finish-sign-up`: what they chose, what they pay now, one pay button (the checkout or card page from spec 043). Every other `/portal/*` path redirects there |
| 6 | Visits | A Service Visit is not made, and a crew does not see a stop, for a customer with the flag (Phase 2) |
| 7 | Reminder and cancel | A daily job (Phase 3): after 1 day an email and WhatsApp reminder, after 3 days the Subscription is cancelled and the Customer disabled. The days are settings in **Evergro Portal Settings**, not code |
| 8 | Area-open messages | Not held. The area-open message path does not read the flag |
| 9 | Existing data | A patch never sets the flag on an existing customer |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Customer` | Standard | Holds the state | Custom field `custom_sign_up_unpaid` (Check). `disabled` means cancelled, not "waiting to pay", and the Subscription status cannot tell a paid first month from an unpaid one before the first invoice is paid |
| `Subscription`, `Sales Invoice`, `Paystack Customer Authorization` | Standard | Where "paid" is read from | None |
| `Evergro Portal Settings` | Ours | Reminder and cancel days (Phase 3) | Two Int fields |

## Data

- Custom field `Customer-custom_sign_up_unpaid` (Check, read only, hidden when off). Fixture. Also in `data-model.md`.

## Phases

### Phase 1: the tracer bullet (flag, server lock, Finish screen)

- Build: the custom field; `make_records` sets it; `portal.services.sign_up_lock` with `is_sign_up_unpaid(customer)`, `assert_paid(customer)` and `clear_on_payment(customer)`; every customer API method calls the guard except the allowed tuple; the first paid invoice or the saved R1 card clears the flag; `/portal/finish-sign-up` and a router guard that sends a locked customer there; the boot data says whether the customer is locked.
- Check automatically: unit tests for the flag set at sign-up, never set for an invited customer, refused API call while locked, allowed call still works, cleared by a paid first invoice and by the saved card; a vitest for the guard; typecheck.
- Check by hand: sign up on `evergro.local` at 414 px and desktop, see the Finish screen only, open `/portal/schedule` and be sent back, pay (test card), see the Home tab.

### Phase 2: no visits before payment

- Build: visit creation and the crew list skip a customer with the flag.

### Phase 3: reminder after 1 day, cancel after 3

- Build: a daily scheduled job and two settings.

## Tests

Backend: `portal/tests/test_sign_up_lock.py`. Frontend: guard test. Playwright: sign up, locked, pay, unlocked.

## Out of scope

Existing customers, invited customers, staff-made customers, changing what the three payment choices cost (spec 043), money format, dark mode.

## Open questions

- A customer who closes the Paystack window mid-payment: the Finish screen must make a new payment link, not reuse a dead one. Check in Phase 1.
- On cancel (Phase 3), should the Lead go back to an open status for the office to call? Proposed: yes, `Lead` status `Lost`.

## Progress

- 2026-12-22: spec written.
