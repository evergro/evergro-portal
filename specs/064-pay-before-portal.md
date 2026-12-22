# Pay before the portal

Date: 2026-12-22
Status: **In progress.** Written by the portal lane agent from the owner's confirmed item 13f (order.md, 2026-12-21). Phases 1 and 2 built and merged locally; Phase 3 open. Not deployed.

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
| 4 | Server enforcement | `customer.get_customer_for_session` stays as it is. Every `portal.api.portal` method except the few the Finish screen needs refuses with `SignUpUnpaid` while the active customer has the flag. The calls that stay open are marked `allow_unpaid=True` at the call: `get_customers`, `get_profile` and `get_notifications` (the page header reads them on every screen, and a 403 there sends the app back to `/portal`), `get_payment_method`, `start_invoice_payment`, `start_card_update` and `get_finish_sign_up` |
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

- Build: `visit_schedule.create_visits_for_subscription` makes no visit for a customer with the flag (the sign-up, the daily job and a plan change all go through it, so the crew list, which reads visits, shows nothing); paying (`clear_on_payment`) makes the visits at once, before the welcome names the first one.

### Phase 3: reminder after 1 day, cancel after 3

- Build: a daily job at 09:00, site time, three settings in **Evergro Portal Settings**: **Remind and cancel unpaid sign-ups** (off), reminder after 1 day, cancel after 3 days (0 is never).
- Reminder, once for each sign-up, by `notify` (bell and push), with the Notification **Sign-up Reminder** (email, shipped off) and the WhatsApp of the same name (shipped off). Not while a payment may be on its way.
- Cancel only when, re-checked with the Customer, its invoices and its Payment Logs locked: still flagged and enabled; no saved card, Payment Entry (draft too), Journal Entry, Service Visit; one running Subscription, not paused or ending; no order or invoice other than the sign-up's own; every invoice wholly unpaid; no log with money, none touched in the last 60 minutes, and Paystack says `failed`, `abandoned` or unknown for each. An error asking Paystack means do not cancel. The reminder must have gone at least the gap between the two settings earlier.
- What cancelling does: cancels the sign-up's own unpaid invoices and its once-off order, closes its pay links, cancels the Subscription and disables the Customer. Nothing is deleted by the portal (frappe_paystack's own daily tidy later removes dead pay links).
- Staff work found: one ToDo to the **Quote follow-up agent**, nothing changed.
- They log in afterwards: the Finish screen says the sign-up was cancelled and offers **Start again**, which makes a new plan from the old one (same yard and plans, next open day, the once-off work again) and asks for the payment. The offer form refuses the same email and says to log in.
- Money arrives afterwards: a Payment Entry for a cancelled sign-up enables the Customer first, so ERPNext can book it, and staff get a ToDo to restart the plan or refund. Money a Payment Log holds and nothing booked does the same at the next run.

Wording (Phase 3):

| Where | Words |
| :--- | :--- |
| Reminder title | Finish your sign-up |
| Reminder body | Your sign-up is not finished, so no visit to your yard is booked yet. Please pay by Friday 25 December 2026, or we cancel the sign-up. (A commercial group reads "property". With cancelling off the second sentence is "Pay to book your first visit.") |
| Email subject | Evergro Landscapers: finish your sign-up, <date> |
| Email | Heading **Finish your sign-up**, Hi <first name>, the reminder body, button **Finish my sign-up**, then **What happens next**: Log in and pay. We book your first visit. The crew arrives on that day. Then "If you have already paid, thank you, and please ignore this. If you need help, reply to this email." |
| WhatsApp | Header **Your sign-up is not finished**, "Hi <first name>,", the reminder body, "If you have already paid, thank you.", button **Finish my sign-up** |
| Finish screen after cancelling | **Your sign-up was cancelled**. It was not paid in time, so no visit is booked and nothing is owed. You can start again with the same plan for the same yard. Button **Start again** |

The reminder is in the `invoices` preference of **Account > Notifications**, so a customer who switched that off on a channel does not get it there.

## Tests

Phase 3: `portal/tests/test_sign_up_chase.py`, `frontend/src/features/finish/finishSignUp.test.ts`.

Backend: `portal/tests/test_sign_up_lock.py`. Frontend: guard test. Playwright: sign up, locked, pay, unlocked.

## Out of scope

Existing customers, invited customers, staff-made customers, changing what the three payment choices cost (spec 043), money format, dark mode.

## Open questions

- A customer who closes the Paystack window mid-payment: the Finish screen must make a new payment link, not reuse a dead one. Check in Phase 1.
- On cancel (Phase 3), should the Lead go back to an open status for the office to call? Proposed: yes, `Lead` status `Lost`. Not built: the Lead is left as it is.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: Phase 1 built. `portal.services.sign_up_lock` (flag, `SignUpUnpaid`, `clear_on_payment`), `get_customer_for_session(allow_unpaid=False)` refuses a locked customer, `sign_up_payment.get_finish_sign_up`, `get_finish_sign_up` API, `isSignUpUnpaid` on the customer account, the router guard and `/portal/finish-sign-up`. Changed from the plan: the page header's `get_profile` and `get_notifications` stay open, because a 403 there sent the app back to `/portal` and the payment pages never opened. The fixture needed its name in the `fixtures` filter in `hooks.py`. Checked on `evergro.local` at 414 px and 1280 px: every `/portal/*` page goes to the Finish screen, Pay opens the checkout, and after a payment the Schedule opens. Backend tests: `test_sign_up_lock` (4, fails without the `mark_unpaid` call), `test_offer_sign_up`, `test_payments`, `test_customer_lookup`. Not done: a Playwright test (needs a seeded unpaid sign-up) and a staff-facing note on the Customer form; both go to the start of Phase 2. A dead Paystack window (open question 1) is not checked yet.
- 2026-12-22: Phase 2 built. No UI change, so no new screenshot; checked by `test_sign_up_lock` (no visits at sign-up or in the daily job, visits after the first payment, fails without the guard). The card hook now runs `clear_on_payment` before the welcome hooks. Full suite: two test files that sign up and then act as an existing customer now clear the flag directly. One old date-dependent failure remains (`test_sign_up_payment`, first visit on the 29th).
- 2026-12-22: Phase 3 built, switched off. `sign_up_chase` (daily job), `sign_up_blockers` (why not to cancel), `sign_up_restart` (Start again), patch `set_sign_up_follow_up_days`. Cancelling runs as its own pass so the row locks are taken before anything is read. A lock cannot stop a brand-new Payment Log made during the run: money on it is caught by the Payment Entry hook or the next run. Screenshots: [cancelled](assets/073/sign-up-cancelled-phone.webp), [desktop](assets/073/sign-up-cancelled-desktop.webp). Not checked against real Paystack or email, or by hand on a site. After merging `main`: the email and WhatsApp words use the spec 068 blocks and `whatsapp/wording.py`, a card charge with no answer also blocks the cancel, `test-portal.local` migrated, full suite 1477 tests OK (2 skipped).

