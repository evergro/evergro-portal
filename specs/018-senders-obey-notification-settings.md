# Senders obey notification settings

Date: 2026-12-01
Status: **Done (2026-12-01).** Wires spec 011's `is_message_allowed` into the customer emails.

## Problem

Spec 011 saves each customer's choice of messages, but no sender asks. A customer who switches off "Invoices and payments" still gets the pay-link email, the plain invoice and the receipt.

## Goal

A customer's choice decides which optional emails they get, in every app that sends them, and a message the customer must receive is always sent. `frappe_paystack` keeps working without the portal installed.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Kinds | Spec 011's five (`reminders`, `completed`, `invoices`, `promotions`, `referrals`). No new kind. The screen's switch **Invoices and payments** is the `invoices` kind. It covers the pay-link email for an invoice or order, the plain invoice for Commercial customers and the payment receipt |
| 2 | Always sent (transactional) | (a) The **card notice**: it tells the customer their card will be charged, with the amount and date, so it cannot be switched off. (b) The pre-charge notice for any auto-charge (frappe_paystack spec 007). (c) The **Portal Invite** and password reset emails: they give access to the account. The first two are not covered by any switch; the screen does not offer one |
| 3 | Optional | Pay-link email, plain invoice, receipt: kind `invoices`, channel `Email`. Staff can still send an invoice by hand (Desk email, **Create → Payment Request** button): a switch controls what the system sends on its own |
| 4 | How `frappe_paystack` asks | `frappe_paystack/utils/notification_settings.py` `is_email_allowed(customer, kind)`. It returns `True` when the `portal` app is not installed, and otherwise calls `portal.services.notifications.is_message_allowed` found by name with `frappe.get_attr`. No import of the portal |
| 5 | The receipt | A Notification's condition sees only `doc`. A `before_submit` hook on Payment Entry sets `doc.flags.is_receipt_opted_out`, and the shipped condition ends with `and not doc.flags.is_receipt_opted_out`. A patch adds the clause to the site's Notification only when its condition still equals the shipped one. Missing flag means send, so a site without the hook still sends |
| 6 | Portal senders | None sends a customer message today (`portal/services` has no `sendmail`). The Portal Invite is transactional (decision 2). No portal code changes |
| 7 | WhatsApp | No sender exists. The guide tells the future sender to call the helper with channel `WhatsApp` |
| 8 | Defaults | Unchanged: no row means invoices on |

## Phases

### Phase 1: frappe_paystack senders (one phase, both repos)

- `frappe_paystack`: helper, `get_email_kind` skips the payment link and plain invoice for an opt-out, the receipt hook, clause and patch.
- Portal: the guide `docs/guides/choose-your-notifications.md` says which messages obey the switch and which are always sent. This spec and `specs/README.md`.
- Check automatically (`frappe_paystack` tests): opt-out gets no link for an invoice or order, no plain invoice, no receipt; the card notice is still sent; no portal installed means allowed; the patch changes only the shipped condition. Check by hand on `evergro.local`: switch Invoices off for a test customer, submit an invoice, no Payment Request; switch on, one is made.

## Tests

`frappe_paystack/tests/test_invoice_emails.py` (`TestNotificationSettings`) and `test_customer_emails.py` (receipt). They use the portal's `save_settings`, so they need the portal on the test site.

## Out of scope

- A switch for the card notice or the pre-charge notice.
- WhatsApp sending.
- Reminders, completed visits, promotions and referrals: no sender exists yet.

## Open questions

1. A customer who turns **Invoices and payments** off and has no saved card gets no pay link and no email at all for a new invoice. They see it in the portal. Confirm the owner accepts that, or choose to always send the first invoice email.

## Progress

- 2026-12-01: Spec written.
- 2026-12-01: Phase 1 done. `frappe_paystack` commit on `version-15` (see its history: payment link, plain invoice and receipt obey the switch). 34 tests in `test_invoice_emails.py` and 27 in `test_customer_emails.py` pass on `test-paystack.local`; the two opt-out tests fail without the change. Changes from the plan: none. Open question 1 still stands.
