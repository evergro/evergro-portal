# Amended documents show their newest version

Date: 2026-12-06
Status: **Built, waits for the owner.** On `feat/053-amend-instead-of-edit`. Billing side: frappe_paystack spec 010.

## Problem

Submitted invoices and orders are changed by cancelling and amending them: frappe_paystack adds the 10% late fee as an amended invoice, and the Pre-pay lapse amends the Sales Order (spec 050). A link, a notification or the payments list that holds the old name shows a cancelled document, or the old amount, so the customer cannot see the late fee or the lost 5% discount.

## Goal

Every place that takes a Sales Invoice, Sales Order or Quotation name shows and pays the newest version of it. `/portal/account/payments/checkout?invoice=ACC-SINV-2026-00262` opens the checkout of `ACC-SINV-2026-00262-1` when that exists, with the late fee as its own line. Old notification rows keep working.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One resolver | `portal/services/amendments.py` `get_latest_version(doctype, name)`: walks the `amended_from` links down from `name` (children are rows whose `amended_from` is the current name), takes the newest by number suffix whose `docstatus` is not 2, and returns `name` itself when nothing newer exists. It never guesses from names: only a row that points at its parent through `amended_from` counts. A chain whose tip is cancelled returns the newest earlier version that is not cancelled, else the name given |
| 2 | Ownership | The caller checks the original name belongs to the customer, then the resolved name too. A resolved document of another customer is refused as not found |
| 3 | Read time | Notification rows are not rewritten. `serialize` resolves a row's link and, for a money row, its amount text, when the list is read. The push and email links are made from the already resolved name |
| 4 | Where | The checkout page, payment start and invoice download (`start_invoice_payment`, `download_invoice`), the transactions list (a cancelled invoice is already not listed; the amended one is), notification rows, the Home cards, `get_checkout_link` for new notifications, and the quote page's lapsed Pre-pay payment |
| 5 | Late fee text | The invoice-overdue notification and the checkout say the fee as its own line. The checkout is frappe_paystack's page, which lists the invoice's rows, so the Late Fee row shows |
| 6 | Amendments are not news | The portal's invoice submit hooks skip `amended_from` documents: the billing day, discounts and birthday discount would be applied twice, and the issued and referral notifications would repeat |
| 7 | Pre-pay | `prepay_balance` already picks the newest submitted order of the quote; the quote page, Home and notifications show its full price (checked in Phase 3) |

## Data

No doctype and no field.

## Phases

### Phase 1: the resolver and the checkout URL

- Build: `amendments.py`, used by `start_invoice_payment` and `download_invoice`, the amend guards on the invoice hooks.
- Check automatically: chain of 1, 2 and 3 amendments, a cancelled tip, another customer's invoice, the API shapes. Playwright: the old name in the checkout URL shows the amended amount and its late fee line.
- Check by hand: `/portal/account/payments/checkout?invoice=ACC-SINV-2026-00262` on `evergro.local`.

### Phase 2: notifications, Home and push

- Build: resolve at read time in the notification list, `get_checkout_link`, the Home cards and the overdue text.
- Check automatically: an old row's link and text show the amended invoice, rows are not rewritten.

### Phase 3: Pre-pay and the quote page

- Build: the quote page and Home show the amended order at its full price everywhere.
- Check automatically: the quote page and notification after a lapse.

## Tests

Backend `tests/test_amendments.py` and the touched suites; Playwright `frontend/e2e/amended-checkout.spec.ts`.

## Out of scope

Amending anything else; changing the checkout page's look.

## Open questions

None.

## Progress

- 2026-12-06: Spec written.
- 2026-12-06: Phases 1 to 3 built together. `services/amendments.py` (resolver), `notification_versions.py` (read-time rows), `send_late_fee_added` (the fee notification), amend guards on the four invoice hooks and the two notification hooks, `start_invoice_payment` returns the resolved `invoice`. Changes from the plan: a draft is never the newest (the customer was not sent it); the resolver walks up to the root first, so a cancelled tip name also resolves; the Home cards show no invoice or order, so nothing to resolve there; the transactions list needs nothing, as cancelled invoices are not listed. Found on the way: the portal's `clear_discounts` and billing-day hooks would have run again on an amendment. Playwright `amended-checkout.spec.ts` (3) and screenshots pass; the dark screenshots equal the light ones because the portal and the checkout have no dark theme.
- Assumption: an invoice posted before an unallocated payment of the customer (for example the R1 card check credit) counts as having money on it, so it keeps the Dunning fee.
