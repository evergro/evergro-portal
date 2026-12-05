# Quotation page: the mockup's look, for guests and inside the portal

Date: 2026-12-05
Status: **Done** (2026-12-05): checked on dev by the owner and squash merged into local `main`.

## Problem

The quote link page (spec 035) is a plain list that does not look like the owner's mockup, offers no way to decline, and a logged-in customer cannot reach a quote inside the portal.

## Goal

A customer opens a quote from the email (no menu) or from a notification or Home inside the portal (with the menu), adds extras, accepts and pays a deposit or Pre-pays, or declines with a reason and can reopen it while it is valid.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Base (owner) | The mockup `QuoteView.vue` and `QuoteSheet.vue`, with a plain green header block (no yellow strokes) |
| 2 | Two addresses, one page (owner) | `/quote/<name>?key=<key>` for anyone with the link; `/portal/quotes/<name>` for the logged-in customer the quote is addressed to. A quote to a Lead has only the link |
| 3 | Pre-pay (owner) | Once-off quotes only, when the total with ticked extras is above `prepay_discount_minimum` (5000): `prepay_discount_percent` (5) off, set as the Sales Order's standard additional discount. Monthly quotes keep spec 043's annual discount |
| 4 | Wording (owner) | Pay-now choices say **Pre-pay** (also "Pre-pay a year" at sign-up). Terms text is not changed |
| 5 | Decline (owner) | Reason first (**Confirm decline** or **Keep my quote**), then ERPNext's standard `declare_enquiry_lost` with a `Quotation Lost Reason`: Too expensive, Found someone else, Not needed now, Wrong scope, Something else. **Reopen** sets it Open again while it is valid |
| 6 | Mockup changes (owner approved) | No counter offer; item description instead of popularity and reason tags; the pay sheet records **Your name** and links the terms; no saved-card row (the Paystack checkout shows it); trust row **Fully insured · Photos after every visit · 4 weeks' notice to cancel**; "We'll confirm your first visit within one working day" |
| 7 | Design suggestions (owner took all four) | Headline "your plan is ready" for monthly quotes, "your quote is ready" for once-off; normal capitals and a smaller headline; "Valid until <date>"; a **Download PDF** link (Frappe's `download_pdf` with the share key) |
| 8 | Core lines | A line that is not optional is locked ("Included") |
| 9 | Home card (owner) | The newest open quote shows a card on Home. It goes when declined, accepted or expired, or when the customer presses its X (remembered per quote as a user default) |
| 10 | Notification | **Quote sent** now opens `/portal/quotes/<name>`; the email keeps the guest link |
| 11 | No Founder approval for now (owner, 2026-12-05: "only the Pre-pay discount") | Patch `switch_off_quote_approval`: `quote_approval_limit` 0 and the Workflow **Quotation approval** inactive; the field defaults to 0. Code and records stay. A new install marks patches done without running them, so it has no Workflow and no limit |
| 12 | Unpaid Pre-pay loses the 5% (owner, 2026-12-05) | A daily job (`services/prepay_expiry.py`) cancels and amends the order once `prepay_unpaid_days` (7) have fully passed and nothing at all was paid. The amended order has the quote's own discount, if any. The customer is told once (Decision 19) |
| 13 | How a Pre-pay order is known | `Sales Order.custom_prepay_accepted_on`, set at acceptance. Orders accepted before this change have none and are not touched |
| 14 | Old payment link | The Payment Request is cancelled and its logs expired with `frappe_paystack`'s `retire_request`. A new link is made only when the customer presses **Pay** (Decision 18) |
| 15 | No order email (changed 2026-12-06) | The amended order is submitted with `frappe_paystack`'s per-document switch `doc.flags[SKIP_EMAIL_FLAG]`; a `frappe_paystack` without it stops the job with an error. Replaces the earlier patch of `get_email_kind` |
| 16 | Accepted is final on the page (owner, 2026-12-06) | As soon as acceptance answers, the page shows **Accepted** (hero badge) without **Accept** or **Not for me**, before any reload. Cause: the page went to the checkout without fetching the quote again, so Back showed it open |
| 17 | Your name is prefilled (owner, 2026-12-06) | The quote's `contact_display`, else the customer name; in the portal the logged-in person's name (assumption: the person logged in, even when not the quote's contact). Still editable and recorded as before |
| 18 | The same link takes the full price (owner, 2026-12-06) | `/quote/<name>?key=` and `/portal/quotes/<name>` offer **Pay** for the amended order's whole outstanding amount. An expired share key opens the page only while that is unpaid; accept, decline and reopen stay refused. The order is known as lapsed when it has no `custom_prepay_accepted_on` but was amended from one that has it, so no new field. The link is made on the press (a POST), an open one is reused, an expired one is retired and remade |
| 19 | The customer is told (owner, 2026-12-06) | Notification **Pre-pay Discount Lapsed** (email) and a **Pre-pay Lapsed** portal notification, once, in the same savepoint as the amendment |
| 20 | The days are on the page (owner, 2026-12-06) | Under Pre-pay: "The discount falls away if unpaid after N days."; hidden when N is 0 |
| 21 | Assumptions (agent, 2026-12-06, owner away) | The email obeys **Invoices and payments** like the other pay-link emails; it falls back to the Customer's email; it ships enabled and a migrate re-enables it; after payment an expired link is invalid again; no PDF link once the quote has expired and the discount lapsed; a Lead's quote notification, if the customer has a login, links to the guest link; a billed, **On Hold** or **Closed** order is not offered for payment |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Quotation`, `Quotation Item` | Standard | The quote, its optional lines | None new |
| `Quotation Lost Reason` | Standard | The decline reason | Five records (patch) |
| `Sales Order` | Standard | Accepted once-off quote; Pre-pay discount | None |
| `Evergro Portal Settings` | Ours | Pre-pay numbers | `prepay_discount_percent`, `prepay_discount_minimum`: no standard setting holds an early-payment discount on an order |
| `DefaultValue` | Standard | The dismissed Home card | None |

## Data

- Settings above; patch `add_quote_decline_and_prepay` (the reasons and the two defaults).
- `Evergro Portal Settings.prepay_unpaid_days`, `Sales Order.custom_prepay_accepted_on`; patch `switch_off_quote_approval`.
- `Evergro Portal Settings.prepay_unpaid_days` is also sent to the page as `prepayUnpaidDays`.
- Notification **Pre-pay Discount Lapsed** and Notification Type **Pre-pay Lapsed** (fixtures).
- Guest API: `pay_shared_quote`, `get_shared_quote`, `accept_shared_quote(…, payment)`, `decline_shared_quote`, `reopen_shared_quote`.
- Customer API: `pay_quote`, `get_quote`, `accept_quote`, `decline_quote`, `reopen_quote`, `dismiss_quote_card`. The customer comes from the session and must be the quote's party.

## Phases

### Phase 1: the page at both addresses

- Build: the payload (names, monthly or once-off, PDF link), the customer API with its ownership check, the mockup page, the sheet, accept with a deposit or Pre-pay.
- Check automatically: backend tests for Pre-pay, ownership and the payload; Playwright `quote-link.spec.ts`.
- Check by hand: a seeded quote at 414 and 1280 px, both addresses.

### Phase 2: decline and reopen

- Build: Decision 5.
- Check automatically: backend decline and reopen, refused when accepted or expired; Playwright.

### Phase 3: Home card, notification, wording, docs

- Build: Decisions 4, 9, 10; guide and screenshots.
- Check automatically: Home payload and dismissal; the notification link.

## Tests

`portal/tests/test_quote_link.py`, `test_quote_page.py`, `test_prepay_expiry.py`, `test_quote_approval.py`; Vitest for the totals; Playwright `quote-link.spec.ts`.

## Out of scope

Counter offers; an **Account** > **Quotes** list; discussing a quote on the page.

## Open questions

1. Closed (owner, 2026-12-05). An order left unpaid after choosing Pre-pay keeps the discount for `prepay_unpaid_days`, then loses it (Decision 12).

## Progress

- 2026-12-05: Spec written from the owner's answers of 2026-12-05.
- 2026-12-05: Phases 1 to 3 built. Changes from the plan: the page takes the total from the required lines plus the added extras; Home's card shows the same figure, not `grand_total`, which counts optional lines. The mockup's camera icon is the eye. Tests: `test_quote_page` (9), `test_quote_link`, Vitest, `quote-link.spec.ts` (4). Checked at 390 and 1280 px in Chromium, not WebKit. Note: the approval limit and the Pre-pay minimum are both R5,000, so every quote that offers Pre-pay needs Founder approval first.
- 2026-12-05: Follow-ups (Decisions 11 to 15): Founder approval off, unpaid Pre-pay loses the discount. The earlier note that every Pre-pay quote needs approval no longer applies. Tests: `test_prepay_expiry` (7), `test_quote_approval` (5), `test_quote_page` (9), `test_quote_link` (8); full backend suite 939 tests, 1 error (`test_download_returns_the_invoice_pdf`, wkhtmltopdf), 1 skipped. The Paystack side is tested with `paystack_transaction` mocked, not against Paystack.
- 2026-12-06: Decisions 16 and 17. `quote-link.spec.ts` accepts at 414 and 1280 px at both addresses with the checkout held back; it fails without the fix. Assumption: a monthly plan needs no change of its own, as the same acceptance answer drives the page. Dev quotes of the owner were not accepted.
- 2026-12-06: Decisions 18 to 21 built (`services/prepay_balance.py`). Tests: `test_prepay_expiry` (15), `test_quote_page` (10), `test_quote_link` (8), Vitest, `quote-link.spec.ts` (9). Checked at 414 and 1280 px in Chromium; WebKit does not start on this server (missing system libraries). The Paystack side is mocked in backend tests.
