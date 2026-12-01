# Payments

Date: 2026-11-23
Status: **Done**, merged into `main` on 2026-11-30 (`dd0cc8f`) and live on production. Changed 2026-11-27 (Pay now on any unpaid invoice, the R1 is credited). Changed 2026-11-29 (the portal checkout is the `frappe_paystack` checkout page in an iframe, saved card on that page, details editable at checkout, invoice download).

## Problem

Customers are billed monthly in advance. They need to see their card and billing history, download an invoice, update their card, and pay an unpaid invoice without phoning the office.

## Goal

Account > Payments shows the one card and links to billing history. A customer can download any invoice as a PDF. A customer can add or update their card. A customer with an unpaid invoice can pay it on one checkout page: with their saved card in one tap, or with a new card in Paystack's own window, and can fix their email, mobile and billing address on the way.

## What the mockup has

- Types: `PaymentCard { type, last4, expiry, cardholder }`, `Transaction { id, date, amount, status: Paid | Due | Overdue, type: Invoice | Payment }`, `CheckoutOrder { invoiceNumber, propertyAddress, billingAddress, serviceDate, customer, lineItems, discountLabel, discountAmount, savedCards }`.
- Routes: `payments`, `payments/transactions`, `payments/card`, `payments/checkout`.
- `CheckoutView` has the service summary, a **Your details** card with **Edit**, a payment method card (saved card or **Add a new card** with card fields), an authorisation line and **Pay**. `CardView` has its own card number fields.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One card per customer | No card: **Add card**. A card: brand, `•••• •••• •••• 4242`, expiry, **Update card**. No remove, no list, no change-default |
| 2 | Active card | `custom_default` stays. The one active card is the default. With legacy data (several active cards) `get_payment_method` returns the default, else the newest. The next successful update deactivates the rest |
| 3 | Cardholder | Paystack does not return a cardholder name. The field is returned empty and the card display hides it |
| 4 | Update card | Charges the **Card check amount** (Evergro Portal Settings, R1) through Paystack to prove the card, and saves it from that payment. The R1 is not refunded. It is recorded as an unallocated advance `Payment Entry` for the customer and allocated to their next invoice, so they pay R1 less on that day. Helper text: "We charge R1 to check your card. It comes off your next invoice." How (owner chose option a, 2026-11-29): `frappe_paystack` gets a card check, a Payment Log linked to the `Customer` that it books as an unallocated advance, and a Property Setter fixture makes **Allocate Advances Automatically** the default on every new `Sales Invoice` |
| 5 | One checkout page | The checkout is the `frappe_paystack` page `/paystack-checkout?reference=…`. The portal does not build its own. `CheckoutView` keeps the portal header and tabs and shows that page in a same-origin iframe with `embed=1`. The mockup's checkout layout moves into the Paystack page, so guests paying from an emailed link see the same page (decided 2026-11-29) |
| 6 | Embed mode | With `embed=1` the Paystack page drops the website navbar and footer and tells the parent page its height and the payment result through `postMessage`. The portal accepts messages from its own origin only |
| 7 | Saved card on the checkout page | Shown and charged only when the session user is linked to the invoice's customer (standard ERPNext Contact link, the same lookup `get_customers_for_session` uses). A guest with the link never sees it (decided 2026-11-29) |
| 8 | Charging the saved card | **Pay** with the saved card charges it on the server through a new `frappe_paystack` method for the logged-in owner. It reuses `charge_saved_card`'s charge path without the staff gateway role check, and checks ownership instead. No Paystack window opens |
| 9 | New card | **Add a new card** shows no card fields, only a note: "You'll enter your card in Paystack's secure window." **Pay** opens the Paystack popup, as the page does today |
| 10 | Edit details | **Edit** lets the logged-in owner change email, mobile and billing address (line, city, postal code). They are saved to the customer's primary Contact and newest Billing `Address`. The name stays read only (spec 007). A guest can only change the receipt email for this payment, as today (decided 2026-11-29) |
| 11 | Billing history | Submitted `Sales Invoice` rows (type `Invoice`) and `Payment Entry` rows (type `Payment`), newest first. Status: `Paid` when nothing is outstanding, `Overdue` when due date has passed, else `Due` |
| 12 | Invoice download | Every invoice row has **Download**. `download_invoice(invoice)` checks ownership and returns the PDF made with the `Sales Invoice` default print format. None is set today, so Frappe's standard format is used. Staff change it in Customize Form, not in code |
| 13 | Pay now | Offered on any unpaid submitted invoice, overdue or not (confirmed 2026-11-27). Full outstanding amount only. One open payment link per invoice: a second **Pay now** reuses it |
| 15 | First subscription invoice with once-off items | Staff may add once-off items (a cleanup) to a subscription's first invoice instead of making a second invoice. The checkout then shows **Due today** as the whole invoice and **Then R… a month until you cancel** from the subscription itself: each plan priced the way ERPNext prices the next invoice (`get_plan_rate` for the current period, times the quantity), less the subscription's own discount. Plan lines are tagged **Monthly**, other lines **Once-off**. The recurring consent names both amounts (added 2026-11-30) |
| 14 | Secrets | `authorization_code` is a Password field. Read it with `doc.get_password(...)` inside the server only. Never fetch it with `get_all`, return it or log it |

## Data

| Item | Source |
| :--- | :--- |
| Card | `Paystack Customer Authorization`: `customer`, `company`, `card_label`, `active`, `customer_code`, `email`, `reusable`, `custom_default`, `channel`, `card_type`, `brand`, `bank`, `last4`, `exp_month`, `exp_year`, `signature`, `authorization_code` |
| Invoices and payments | `Sales Invoice`, `Payment Entry` |
| Invoice PDF | `frappe.get_print` with the default print format, rendered to PDF |
| Payment page | `frappe_paystack`: `/paystack-checkout` reading a `Paystack Payment Log` by reference, `create_payment_link`, `record_consent`, `charge_saved_card` |
| Details | Standard `Contact` (`email_ids`, `phone_nos`) and `Address` (Billing). No new fields |

No new doctype or custom field.

## Phase 0 facts (2026-11-29, `evergro.local`)

- **Card fields.** Every field in the Data table exists on `Paystack Customer Authorization`. `custom_default` is a portal fixture. One active card on the site, no customer has more than one, so there is no legacy data to clean.
- **Customer role.** `Customer` has no `DocPerm` on `Sales Invoice`. Website users read invoices through `erpnext.controllers.website_list_for_contact.has_website_permission`. So `create_payment_link` and `charge_saved_card` (both call `check_permission`) refuse a customer. Frappe's print view does let a website user print their own invoice (`validate_print_permission` falls back to `has_website_permission`), but the portal still serves the PDF itself, so it checks the active customer and that the invoice is submitted. The portal checks ownership with `assert_owns` and then calls the lower-level code.
- **Print formats.** `Sales Invoice` has no default print format. Enabled: `Sales Invoice Print`, `Sales Invoice PD Format v2`, `Sales Invoice Return`, `Sales Auditing Voucher`.
- **Advances.** `Accounts Settings.auto_reconcile_payments` is 0. `Sales Invoice` has `allocate_advances_automatically`, off by default. Phase 3 must set it, or allocate the R1 advance, on the next invoice (Decision 4).
- **Gateway.** One `Paystack Gateway Setting` (`Evergro Landscapers Test`, company `Evergro`) with `checkout_mode` `Inline`, so new cards use the popup.
- **`frappe_paystack` API.**
  - `create_payment_link(doctype, docname, amount=None, currency=None) -> str`: needs read on the document. For a Sales Invoice it makes a submitted `Payment Request` and returns `/paystack-checkout?reference=<log>`. The amount is capped at the outstanding amount.
  - `validate_payment_link(docname) -> dict`: guest, returns `get_public_data()`.
  - `record_consent(reference, save_card=0, consent=0) -> bool`: guest, POST, rate limited. A subscription invoice must have consent and always saves the card.
  - `charge_saved_card(doctype, docname, authorization, amount=None) -> str`: needs the gateway role (staff). Checks the card belongs to the document's customer and is usable, makes a payment link, charges the authorization, throws unless Paystack captured the money, returns the log name.
  - Completion: the Paystack webhook (`paystack_webhook`, signature and IP checked) finds the log through `metadata.reference`, marks it `Processed`, makes the `Payment Entry`, and stores the card through `capture_authorization` when `save_card` is set.
- **Uncommitted work.** `frappe_paystack` had uncommitted Summer Special changes in the checkout files. They were committed as-is on its branch `feat/summer-special` (`2f0b3cc`) on 2026-11-29. The 009 work in `frappe_paystack` branches from there as `feat/009-portal-checkout`.

## Code

```python
# portal/api/portal.py
@frappe.whitelist()
def get_payment_method() -> dict | None:
	return payments.get_payment_method(get_customer_for_session())


@frappe.whitelist()
def get_transactions() -> list[dict]:
	return payments.list_transactions(get_customer_for_session())


@frappe.whitelist()
def download_invoice(invoice: str) -> None:
	customer = get_customer_for_session()
	assert_owns("Sales Invoice", invoice, customer)
	payments.send_invoice_pdf(invoice)  # sets frappe.local.response to the PDF


@frappe.whitelist(methods=["POST"])
def start_card_update() -> dict:
	return payments.start_card_update(get_customer_for_session())  # {"url": "/paystack-checkout?reference=…"}


@frappe.whitelist(methods=["POST"])
def start_invoice_payment(invoice: str) -> dict:
	customer = get_customer_for_session()
	assert_owns("Sales Invoice", invoice, customer)
	return payments.start_invoice_payment(
		invoice
	)  # {"url": "/paystack-checkout?reference=…"}, reused while open
```

```python
# frappe_paystack/api.py (new, for the logged-in owner on the checkout page)
@frappe.whitelist(methods=["POST"])
def pay_with_saved_card(reference: str, authorization: str) -> str: ...


@frappe.whitelist(methods=["POST"])
def update_payer_details(
	reference: str, email: str, mobile: str, address_line1: str, city: str, pincode: str
) -> dict: ...
```

## Phases

### Phase 0: facts

Done 2026-11-29. See **Phase 0 facts**.

### Phase 1: read the card

- `get_payment_method` as in Decision 2. Bind `CardView` and `PaymentCardDisplay`.
- Backend tests: no card, one card, several active cards (default wins, else newest), another customer's card never returned.
- Security test: no response and no log line contains `authorization_code`. Mutation check: add it to a response and watch the test fail.
- By hand: Account > Payments > Active Card shows the test card.

### Phase 2: billing history and invoice download

- `list_transactions`. Bind `TransactionsView`. Each invoice row gets **Download**, a link to `download_invoice`.
- `download_invoice` returns `application/pdf` named `<invoice>.pdf`.
- Backend tests: paid, due and overdue invoices, a payment entry, a cancelled invoice (excluded), another customer's invoices (excluded). Download: own invoice returns a PDF, another customer's invoice and a draft are refused as not found.
- Playwright: the list matches the test data, and **Download** gets a PDF.

### Phase 3: embedded checkout with a new card

- `frappe_paystack`: `embed=1` mode on `/paystack-checkout` (Decision 6). **Payment method** shows **Add a new card** with the note from Decision 9. Pay opens the popup as today.
- Portal: `start_invoice_payment` makes or reuses the payment link (Decision 13). **Pay now** on a transaction goes to `/portal/account/payments/checkout?invoice=<name>`. `CheckoutView` asks for the link and shows it in an iframe that grows to the page height. On a success message it shows the mockup's **Payment received** card.
- Tests: backend, another customer's invoice refused, a paid invoice refused, two calls return the same link. `frappe_paystack` JS test: embed mode posts height and result. Playwright with Paystack mocked: Pay now opens the checkout and a success message shows the received card.
- By hand: pay a test invoice with Paystack's test card inside the portal.

### Phase 4: saved card on the checkout page

- `frappe_paystack`: for the logged-in owner (Decision 7) the page shows the saved card first and selected. `pay_with_saved_card` (Decision 8) charges it and the page shows the result without a popup.
- Tests: a guest gets no card in the page data and is refused by `pay_with_saved_card`, another customer's user is refused, another customer's card is refused, a paid invoice is refused, a double tap charges once. The page data never holds `authorization_code`.
- By hand: pay a test invoice with the saved test card.

### Phase 5: edit details at checkout

- `frappe_paystack`: **Edit** shows email, mobile and billing address for the owner, email only for a guest. `update_payer_details` saves them (Decision 10) and the page shows the new values.
- Tests: owner saves to `Contact` and `Address`, a guest and another customer's user are refused, bad email and empty address refused.
- By hand: edit the mobile at checkout, reload, and see it kept. It is the billing contact's number, so Account > Profile (the login's own number, spec 007) does not change.

### Phase 6: card screen and update

- `start_card_update` creates the R1 payment through `frappe_paystack` and returns its URL. `CardView` shows it embedded like the checkout. The customer returns to `/portal/account/payments/card` afterwards.
- On success the new card is active and default, the others are deactivated, and the R1 is recorded as an advance for the next invoice. On failure the old card stays and an error shows.
- Remove `get_invoices`, `get_payment_methods`, `set_default_payment_method` and `remove_payment_method` from `portal/api/portal.py`.
- Backend tests: success, failure, the R1 advance is created once, and the callback run twice changes nothing more. Hand check in Paystack test mode with a test card.

### Phase 8: subscription invoice with once-off items

- `frappe_paystack`: `subscription_view` in `utils/checkout.py` gives `monthly_text`, `period_text`, each line's `recurring`, and `consent_text`; `record_consent` stores that text. The page shows both amounts and tags the lines.
- Tests: a subscription invoice with a R800 plan and a R1,500 cleanup shows R2,300 today and R800 a month; a percentage discount on the subscription lowers the monthly amount; a plain invoice shows no monthly line; the stored consent names both amounts.
- By hand: such an invoice for a test customer, opened in the portal and as a guest.

### Phase 7: docs

- Light and dark screenshots of every payment screen. Update `docs/` in the portal and `README.md` in `frappe_paystack` for embed mode, the saved card and editing details.

## Tests

- Backend: `portal/tests/test_payments.py`, and `frappe_paystack/tests/test_checkout_owner.py` for the saved card and details.
- `frappe_paystack` JS: `js-tests/checkout_page.test.js`.
- Playwright: `e2e/payments.spec.ts` with Paystack mocked.

## Out of scope

- Removing a card or choosing between cards.
- Changing the billing day. Spec 016 adds it (decided with the owner 2026-11-30).
- Refunds.
- Paying part of an invoice.
- Changing the customer name at checkout (spec 007).

## Open questions

None. The R1 booking (Phase 6) was decided on 2026-11-29: option (a), see Decision 4.

Decided with the owner on 2026-11-29: iframe mount, saved card for the logged-in owner only, email, mobile and billing address editable.

## Progress

- [x] Phase 0. 2026-11-29. Facts recorded. Changed from the plan: the checkout moved into the `frappe_paystack` page (Decision 5), and download, saved card on that page and editing details were added. Phases renumbered: card update moved after checkout, because it reuses the embedded page.
- [x] Phase 1. 2026-11-29. `get_payment_method`, `usePaymentMethod`, `CardView` bound, with a **No card yet** state and **Add card**. Changed from the plan: `PaymentCard.type` is now any brand name, not only Visa or Mastercard, because Paystack also returns brands like Verve. The card display shows the name for other brands. The log line check became a check that `authorization_code` is never among the fetched fields, because the service logs nothing. Mutation check done: adding it to the fields fails the test.
- [x] Phase 2. 2026-11-29. `get_transactions`, `download_invoice`, `useTransactions`, `TransactionsView` bound with a **Download** icon link on each invoice row. Changed from the plan: the Phase 0 fact about printing was wrong (website users may print their own invoices). Credit notes (`is_return`) are left out of the history. `seed_payments` in `e2e_seed.py` makes the demo card and three demo invoices.
- [x] Phase 3. 2026-11-29. `frappe_paystack` (`feat/009-portal-checkout`, `d7944c4`): `?embed=1` drops the navbar and footer and posts `height`, `overlay` and `result` messages; the payment method card shows **Add a new card** with the note. Portal: `start_invoice_payment`, `useStartInvoicePayment`, `useCheckoutFrame`, `CheckoutView` as a frame; **Pay now** on every unpaid invoice; **Pay Current Invoice** opens the oldest unpaid one. Changed from the plan: ERPNext's `make_payment_request` needs create on Payment Request, which customers never have, so `frappe_paystack` got `make_payment_link_for_owner`, which runs as Administrator after the portal checks ownership (the same pattern its webhook uses). Paystack's popup fills the frame, so the portal makes the frame fill the screen while the popup is open (`overlay` message). The old `CheckoutOrder` type and its mocks were removed. Hand check: a Paystack test-mode payment inside the portal showed **Payment received**. The invoice stays unpaid on `evergro.local` because Paystack's webhook cannot reach a local site. A Hosted gateway (redirect) is not supported inside the frame; the site uses Inline. Two `checkout_page.test.js` tests in `frappe_paystack` already failed before this work and still do.
- [x] Phase 4. 2026-11-29. `frappe_paystack`: `owner_view` adds `is_owner`, `owner_email` and `saved_cards` to the page data for the logged-in owner only; the saved card is listed first and selected; `pay_with_saved_card` charges it through `charge_log_with_card`, now shared with `charge_saved_card`. Changed from the plan: the backend tests are in the portal (`portal/tests/test_checkout_owner.py`), because `frappe_paystack`'s suite needs ERPNext's `_Test Company` fixtures, which this site lacks (14 of its saved-card tests error in setup before and after this work). Ownership uses ERPNext's `get_parents_for_user`, not `frappe_paystack`'s `customer_for`, which only finds customers through `Contact.email_id` and misses the portal's Portal Users link. Double tap: the log row is locked and a second saved-card charge on a link already charged is refused. Bug found by the hand check and fixed with a test: Paystack needs an email, and a card and customer without one now fall back to the payer's login email. The page shows the server's reason for a decline. Hand check in Paystack test mode: a real saved test card paid `ACC-SINV-2026-00024` with no window, and verifying the charge settled it. Follow-up 2026-11-29: checked against Paystack test mode, a reused reference is refused ("Duplicate Transaction Reference"). Fixed in `frappe_paystack/utils/attempts.py`: each attempt checks the last reference with Paystack; paid is settled as the webhook would and not charged again, failed or abandoned gets `name-2`, `name-3` (the log stays in `metadata.reference`), still processing is refused. Hand check: open the window, close it, pay with the saved card: charged as `-3`, and reopening the invoice booked it. The same check found that the dev customer Gomolemo's "unpaid" invoices had been paid at Paystack with no webhook; opening each one now books it. It also found that an open Payment Request for another amount (the Summer Special R1) made ERPNext bill too little or refuse; those are now cancelled and their links expired before a customer's link is made. `get_payable_amount` read a paid invoice as owing its total; fixed for submitted documents. Cache fix: the checkout script and styles are versioned by file time, so browsers stop running an old script (why **Edit** did not show for Gomolemo).
- [x] Phase 5. 2026-11-29. `frappe_paystack`: `update_payer_details` and `utils/payer_details.py`; the page's **Edit** shows email, mobile, billing address, city and postal code for the owner, and email only for a guest with no email on file. Changed from the plan: the details are the customer's billing contact (primary `Contact`, copied to `Customer.email_id` and `mobile_no` the way ERPNext's `create_primary_contact` does), not the login's own phone on Account > Profile, so the hand check reloads the checkout instead. A billing address that is also the preferred shipping (service) address is never moved: a new billing address is added. The owner's login email fills the receipt email when the customer has none.
- [x] Phase 6. 2026-11-30. `frappe_paystack`: `utils/card_check.py` (a Payment Log linked to the Customer, seen by the page as a one-line **Card check** order, booked by `book_customer_advance`), `confirm_payment_attempt` (books a payment as soon as Paystack confirms it, no wait for the webhook), card-check wording on the page. Portal: `start_card_update`, `keep_one_card` on `Paystack Customer Authorization`, `card_check_amount` setting with patch `set_card_check_amount`, Property Setter fixture, `CardView` embeds the card check; `get_invoices`, `get_payment_methods`, `set_default_payment_method` and `remove_payment_method` removed, and the API guard now treats `invoice` as a record argument. Hand check in Paystack test mode as Gomolemo: the card check was taken and the card saved as the default. On 2026-11-30, with the owner's go-ahead, the site's Paystack **Payment Gateway Account** and **Suspense Account** were moved from `1100 - Cash In Hand - E` (a group account) to the `Paystack - E` bank ledger; a real test-mode card check then booked R1 there as an unallocated advance. The earlier failed attempt had left `ACC-PAY-2026-00042` submitted with ledger rows on the group account while its log said not booked (a `frappe_paystack` bug, now fixed: a failed booking rolls back to a savepoint). That log was linked to `ACC-PAY-2026-00042` so the retry sweep cannot book it twice; the entry itself and the older test-mode invoice payments on `1100 - Cash In Hand - E` were left as they are. The tests book to a ledger account of their own. Also fixed while testing: the template showed a one-line item description only inside the bullet list.
- [x] Phase 7. 2026-11-29. Guides `docs/guides/see-and-download-your-invoices.md` and `docs/guides/pay-an-invoice.md`, API entries in `docs/reference/api.md`, light screenshots from `e2e/docs-screenshots-payments.spec.ts` (no dark mode yet, per `DOCS.md`), and the `frappe_paystack` README. Changed from the plan: done before Phase 6, which is blocked, so the card update screen is not documented yet. Full suites pass: 241 backend tests, 94 unit tests, 88 Playwright tests.
- [x] Phase 8. 2026-11-30. `subscription_view`, `recurring_amount` and `period_text` in `frappe_paystack/utils/checkout.py`; lines tagged **Monthly** or **Once-off**; `record_consent` stores the consent the page showed. Hand check on `evergro.local`: a first invoice with Weekly Lawn Care R800 and a R1,500 cleanup showed R2,300 today and R800 a month in the portal and to a guest; the demo invoice was cancelled afterwards. The guide's screenshot was taken by hand, because the screenshot script's demo data has no such invoice. The Summer Special keeps its own wording.
- 2026-11-30: Merged into `main` (`dd0cc8f`); the `frappe_paystack` side is in `version-15`. Both are on production since the deploy of 12:53. The status line said "not merged" until this entry.
- 2026-12-01: The card check's consent box is the checkout page's (`frappe_paystack` spec 007, `?embed=1`), so the portal calls nothing new. The card check now needs the tick before **Pay**: `e2e/payments.spec.ts` and the screenshot spec tick it, and the guide says so.
