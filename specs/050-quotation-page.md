# Quotation page: the mockup's look, for guests and inside the portal

Date: 2026-12-05
Status: **Built** (2026-12-05), on `feat/050-quotation-page`; waits for the owner's check. Builds on spec 035.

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
- Guest API: `get_shared_quote`, `accept_shared_quote(…, payment)`, `decline_shared_quote`, `reopen_shared_quote`.
- Customer API: `get_quote`, `accept_quote`, `decline_quote`, `reopen_quote`, `dismiss_quote_card`. The customer comes from the session and must be the quote's party.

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

`portal/tests/test_quote_link.py`, `test_quote_page.py`; Vitest for the totals; Playwright `quote-link.spec.ts`.

## Out of scope

Counter offers; an **Account** > **Quotes** list; discussing a quote on the page.

## Open questions

1. (assumed) A Pre-pay discount is put on the Sales Order when the customer chooses Pre-pay. If they leave the checkout without paying, the order still carries the discount; the page keeps offering the payment, and the office sees the acceptance comment.

## Progress

- 2026-12-05: Spec written from the owner's answers of 2026-12-05.
- 2026-12-05: Phases 1 to 3 built. Changes from the plan: the page takes the total from the required lines plus the added extras; Home's card shows the same figure, not `grand_total`, which counts optional lines. The mockup's camera icon is the eye. Tests: `test_quote_page` (9), `test_quote_link`, Vitest, `quote-link.spec.ts` (4). Checked at 390 and 1280 px in Chromium, not WebKit. Note: the approval limit and the Pre-pay minimum are both R5,000, so every quote that offers Pre-pay needs Founder approval first.
