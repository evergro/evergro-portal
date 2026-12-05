# Quote link page: view, accept and pay a deposit

Date: 2026-12-02
Status: **Built** (Phases 0 to 3, 2026-12-02). Open question 1 (who holds Founder) is for the owner. Founder approval is switched off since 2026-12-05 (spec 050 Decision 11).

## Problem

A customer gets a quote only as a PDF in an email (spec 020); to accept it they phone or reply, and the office turns it into work by hand. The owner decided on 2026-12-01 that the quote link page lives in the portal, opened by guests with a secure link, so customers view, accept and pay a deposit themselves, and that follow-ups then go on days 1, 3 and 7 with that link (roadmap, owner decisions on the business notes). Today 22 of 49 production quotes expired.

## Goal

Every quote email carries a link. The customer opens it on their phone without logging in, sees the quote in plain words, ticks any optional extras, accepts it, and pays the deposit with Paystack. A monthly service quote becomes a subscription and the customer gets a portal login; a once-off job becomes a Sales Order. A quote above R5,000 cannot go out before a founder approves it.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where (owner, 2026-12-01) | In the portal, route `/quote/<name>?key=<key>`, a guest page in the promo style. AGENTS.md said `evergro_core`; the later owner decision wins and AGENTS.md is corrected |
| 2 | The secure link | Frappe's standard **Document Share Key** (`doc.get_document_share_key(expires_on)`), valid until the quote's `valid_till`, checked on every request. No custom token field |
| 3 | What the page shows | The quote number, date and valid-till, the property, each line in plain words with its amount, optional lines with a tick, the total updating with the ticks, the terms (the Quotation's standard `terms`) and **Accept quote** |
| 4 | Optional extras (owner: "optional quote lines the customer ticks") | `Quotation Item.custom_is_optional` (Check). An optional line is left out of the total until ticked. ERPNext's `is_alternative` was considered: it means "instead of", not "as well as" |
| 5 | Accept | Records who accepted (the name typed), when, the ticked lines and the terms version as a standard **Comment** on the Quotation. Then, by the quote's lines: with a package line (spec 028) it starts the subscription (spec 028 Decision 10) and invites the customer to the portal (spec 017's invite); otherwise it makes a standard **Sales Order** from the quote (ERPNext `make_sales_order`, which sets the quote **Ordered**) without the unticked optional lines |
| 6 | Deposit | `Evergro Portal Settings.quote_deposit_percent` (Percent, default 50) of a once-off Sales Order, paid through `frappe_paystack`'s Payment Request page for that Sales Order. A subscription takes no deposit: the card check of spec 009 instead |
| 7 | Founder approval above R5,000 (owner) | A standard **Workflow** on Quotation (fixture): Draft → Pending approval → Approved, where a quote with `grand_total` above `quote_approval_limit` (setting, 5000) needs a user with the role **Founder** (new Role record) to approve before it can be submitted. Below the limit it goes straight to Approved |
| 8 | Follow-up days (owner) | The three Notifications move from days 3, 7 and 14 to **1, 3 and 7**, and each email carries the link instead of only the PDF. Spec 020's ToDo job follows the Notifications unchanged |
| 9 | Customer or lead | A quote to a Customer works as above. A quote to an ERPNext Lead makes the Customer at accept (spec 028 Decision 5's service) |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Quotation`, `Quotation Item` | Standard | The quote | New `Quotation Item.custom_is_optional` (Check), Decision 4 |
| `Document Share Key` | Standard (Frappe v15) | The guest link | None |
| `Sales Order` | Standard | An accepted once-off quote | None |
| `Subscription` | Standard | An accepted service quote (spec 028) | None |
| `Payment Request` | Standard, with `frappe_paystack` | The deposit | None |
| `Workflow`, `Workflow State`, `Workflow Action Master`, `Role` | Standard | Founder approval | New fixture records and the Role **Founder** |
| `Notification` | Standard (spec 020 fixtures) | Days 1, 3 and 7 with the link | Changed records |
| `Comment` | Standard | Who accepted, what and when | None |
| `Evergro Portal Settings` | Ours | `quote_deposit_percent`, `quote_approval_limit` | Two new fields: no standard setting holds a deposit or an approval limit |

## Data

- `Quotation Item.custom_is_optional` (Check).
- `Evergro Portal Settings.quote_deposit_percent` (Percent, 50), `quote_approval_limit` (Currency, 5000).
- Fixtures: Workflow **Quotation approval**, Role **Founder**, the changed Notifications.
- API (guest, rate limited): `get_shared_quote(name, key)`, `accept_shared_quote(name, key, accepted_by, optional_lines, terms_version)` returning the next step (portal invite, or the deposit page URL).

## Phases

### Phase 0: facts

- On `evergro.local`: `get_document_share_key` and its expiry on v15; ERPNext `make_sales_order` with some lines left out; a Workflow with a condition on `grand_total`; how `frappe_paystack` makes a Payment Request page for a Sales Order. Production: who would hold **Founder** (owner to name; until then System Manager approves).

### Phase 1: the page and the link (tracer bullet)

- Build: the share key on submit, `get_shared_quote`, the page, the link in the Day 1 email.
- Check automatically: a valid key shows the quote; a wrong, missing or expired key shows the same "This link is not valid" page; nothing of another quote leaks; rate limit.
- Check by hand: submit a demo quote, open the link in a private window at 414 px.

### Phase 2: accept, optional lines and the deposit

- Build: `custom_is_optional`, the ticks, accept (Decision 5), the deposit (Decision 6).
- Check automatically: accept with one optional line makes a Sales Order with it and without the other, the quote is Ordered, the Comment holds the name and the version, accepting twice is refused; a package quote starts a subscription and sends the invite; the deposit page amount is 50%.
- Check by hand: accept a once-off quote and pay the deposit in Paystack test mode.

### Phase 3: founder approval and the new follow-up days

- Build: the Workflow, the Role, the settings, the Notifications on days 1, 3, 7 with the link.
- Check automatically: a quote of R6,000 cannot be submitted without approval and can after; R4,000 can; the Day 1 email has a working link; the follow-up ToDos follow the new days.
- Check by hand: screenshots `quote-link-phone-light.webp`, `quotation-approval-desk-light.webp`; guide `docs/guides/send-a-quote-link.md`; `follow-up-open-quotes.md` updated.

## Tests

`portal/tests/test_quote_link.py`, `test_quote_approval.py`, `test_quote_follow_up.py` (days); Playwright `quote-link.spec.ts`.

## Out of scope

- Editing a quote from the page, chat about a quote, e-signatures beyond the typed name.

## Open questions

1. Who holds the **Founder** role (owner)? Until named, System Manager can approve.

## Progress

- 2026-12-02: Spec written from the owner's decisions of 2026-12-01 (roadmap) that no spec carried yet.
- 2026-12-02, Phase 0 (facts, `evergro.local`, Frappe v15): `get_document_share_key(expires_on)` reuses a key only for the same `expires_on`, so the key is asked for with the quote's `valid_till` every time; `/printview` also honours it (same content as the PDF). ERPNext's `_make_sales_order` maps every non-alternative row and `_make_customer` turns an ERPNext Lead into a Customer (Decision 9 uses it, not spec 028's CRM Lead service, because a Quotation's party is an ERPNext Lead). Leaving optional rows out makes ERPNext set the quote **Partially Ordered**. A Workflow transition condition sees `frappe.db.get_value` only, and a Single's value comes back as a string. A plain `doc.submit()` skips the Workflow's transitions (Frappe sets the first submitted state), so the limit is also checked in `before_submit`. `frappe_paystack.make_payment_link_for_owner(order, amount)` makes the Payment Request and the `/paystack-checkout/<log>` page for a Sales Order. Dev has Paystack Gateway Setting **Evergro Landscapers Test** and no Workflow on Quotation.
- 2026-12-02, Phases 1 to 3 built in one commit (time box of the 2026-12-02 build): `portal/services/quote_link.py` (key on submit, `get_shared_quote`, the Jinja method `get_quote_link`), `quote_accept.py` (accept, Sales Order and deposit, or subscription and invite), `quote_approval.py` (the `before_submit` guard), the patches `make_quotation_approval_workflow` and `remove_quote_follow_up_day_14`, the guest page `/quote/<name>?key=` (`QuoteView.vue`), the follow-ups on days 1, 3 and 7 with the link. Changes from the plan, each in decisions #109 to #116: the Workflow, Role, states and actions are made by a patch, not fixtures; the Workflow sends no email alerts; the quote is set **Ordered** after a partial order; an accepted quote's link still offers the unpaid deposit; the Sales Order is delivered after `first_visit_lead_days`; a package quote's once-off lines use spec 029's once-off order. Tests: `test_quote_link` (8), `test_quote_approval` (4), `test_quote_follow_up` (11, days and link), plus `test_offer_subscription`, `test_property_quotation`, `test_fixtures`, `test_patches`, `test_offer_sign_up` still pass; Vitest `useSharedQuote.test.ts`; Playwright `quote-link.spec.ts` (2, Chromium at 414 px, real Payment Request on dev). Screens: the page at 414 and 1280 px (Chromium; WebKit cannot start on this server, owner to open it on the iPhone), the Desk approval menu. Screenshots `quote-link-phone-light.webp`, `quotation-approval-desk-light.webp`; guide `send-a-quote-link.md`; `follow-up-open-quotes.md`, `where-to-find-it.md`, `api.md` updated. The app has no dark theme, so no dark screenshots. Not done by hand: paying the deposit in Paystack test mode (no webhook on dev, memory note).
