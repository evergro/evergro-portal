# One charge on the billing day

Date: 2026-12-02
Status: **Blocked** by a `frappe_paystack` spec (one Payment Log for several invoices), not written yet. Was spec 016 Phase 5 (nice to have).

## Problem

A customer with two properties, or a subscription and a once-off order, has several invoices due on their billing day (spec 016). `frappe_paystack` charges the saved card once for each invoice, so the customer sees several charges on one day and the bank fees double.

## Goal

On the billing day a customer's card is charged once for everything due, and one payment is allocated across those invoices.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Which app | The charge belongs to `frappe_paystack` (it owns Payment Requests, Payment Logs and the daily collection, its spec 005). Today a Payment Log links one document. The portal part is small: the billing day already makes the invoices fall due together |
| 2 | What the portal does | Nothing new on screen: **Payments** already lists the invoices; after this, a customer with several invoices due sees one line "Charged R… on {date} for 2 invoices" in Transactions, from the Payment Entry the charge books |
| 3 | Order | After `frappe_paystack` can pay several invoices with one Payment Entry (standard ERPNext allows several references on one Payment Entry) |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Sales Invoice` | Standard | Invoices due together | None |
| `Payment Entry`, `Payment Entry Reference` | Standard | One payment for several invoices | None |
| `Paystack Payment Log`, `Payment Request` | `frappe_paystack` | The charge | Changed in `frappe_paystack`, not here |

## Data

None in the portal.

## Phases

### Phase 0: facts

- Read `frappe_paystack` spec 005 and its collection job; record how many production customers have more than one invoice due on one day (read only).

### Phase 1: the transactions line (after the `frappe_paystack` spec ships)

- Build: the Transactions list groups a Payment Entry with several references into one line.
- Check automatically: a Payment Entry with two invoice references shows one line with both invoice numbers; a normal one is unchanged.
- Check by hand: the demo customer with two invoices on one day.

## Tests

`portal/tests/test_payments.py` (grouped line).

## Out of scope

Everything in `frappe_paystack`: the charge, the log, the booking.

## Open questions

1. Is this still wanted once most customers have one property? Production on 2026-12-02: 27 subscriptions for 28 enabled customers.

## Progress

- 2026-12-02: Spec written from spec 016 Phase 5. Blocked until `frappe_paystack` has its spec.
