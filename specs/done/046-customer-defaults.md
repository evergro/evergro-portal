# Customer defaults

Date: 2026-12-05
Status: **Done** on `fix/customer-defaults-2026-12-05`.

## Problem

On 2026-12-05 the supervisor set the customer defaults on production by hand, with the owner's approval: payment terms, price list, territory, the fortnightly uplift, the weed control rate and the standard quotation and invoice terms. A new site, dev and the next deploy do not have them, and staff have no way to see in the setup guide whether they are set.

## Goal

Every site gets the same customer defaults production has, without overwriting a value staff set; a new customer made in Desk gets its garden as a Service address; and the staff setup guide shows **Set customer defaults** ticked only when the defaults are in place.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Only empty values | The patches fill a value only when it is empty. A Link that holds ERPNext's install value **All Territories** (Selling Settings territory) counts as empty, since staff never chose it. A Check (`automatically_fetch_payment_terms`) is 0 until set, so 0 counts as empty. Frappe runs a patch once, so a value staff change later is never touched again |
| 2 | Due on Receipt | A Payment Terms Template **Due on Receipt** with one term: 100%, 0 days after the invoice date, no Payment Term link (ERPNext needs one only when "allocate payment based on payment terms" is on). Made when missing; an existing one is left as it is |
| 3 | Where the defaults go | The default Company's `payment_terms` (Due on Receipt) and `default_selling_terms` (Standard Quotation Terms); Customer Group **Residential** `payment_terms` (Due on Receipt) and `default_price_list` (Standard Selling, only when that Price List exists); Selling Settings `territory` **South Africa** (made under All Territories when missing); Accounts Settings `automatically_fetch_payment_terms` = 1 |
| 4 | Portal settings | `fortnightly_uplift_percent` gets the default 30 and `weed_control_rate_per_square_metre` 0.58 in the doctype, so a new site gets them through `fill_portal_settings_defaults`. A site that saved 0 (dev, tests) gets them from the patch, like `set_clean_up_percent_default` (spec 045): the migrate that added the field stored 0, so 0 counts as not set. Production already has 30 and 0.58 |
| 5 | Terms | A patch makes **Standard Quotation Terms** and **Standard Invoice Terms** with production's approved text when they are missing. Existing terms are never rewritten |
| 6 | Desk quick entry | ERPNext's "new Customer" quick entry makes the customer's first address as **Billing** (`erpnext.selling.doctype.customer.customer.make_address` sets no type, and Billing is the first option). For Evergro that address is the garden, so a Customer `on_update` hook sets the address it just made to **Service**. It is already the Preferred Billing Address (`is_primary_address`), as spec 041 asks. ERPNext core is not changed |
| 7 | Make customer and the offer | Already right, checked: the offer makes a lead's garden **Service** (`offer_property`), and Make customer turns an **Other** address into Service and ticks Preferred Billing when the customer has none (`lead_customer.make_service_address`). A Billing address stays Billing (spec 041). Not changed |
| 8 | Setup guide | One step **Set customer defaults** before **Invite your customers**. It ticks when every default in Decision 3 is set, the two terms exist and the weed control rate is above 0. The fortnightly uplift is not checked: 0 is a real choice (same price as weekly) |
| 9 | A site without a company | The patch skips what it cannot fill (no default Company, no Residential group, no Standard Selling price list). The setup guide step stays open until staff fill it |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Payment Terms Template` | Standard | Due on Receipt | Record **Due on Receipt** |
| `Company` | Standard | Default payment terms and default selling terms | None |
| `Customer Group` | Standard | Residential's payment terms and price list | None |
| `Territory` | Standard | South Africa | Record when missing |
| `Selling Settings`, `Accounts Settings` | Standard | Default territory, fetch payment terms | None |
| `Terms and Conditions` | Standard | Standard Quotation Terms, Standard Invoice Terms | Records when missing |
| `Address` | Standard | The quick entry's address becomes Service | None |
| `Evergro Portal Settings` | Ours | Fortnightly uplift and weed control rate | No new field; defaults 30 and 0.58 |
| `Onboarding Step` | Standard | Set customer defaults | Record (fixture of the module) |

## Data

- Patch `portal.patches.set_customer_defaults`: Decisions 1 to 4.
- Patch `portal.patches.seed_standard_terms`: Decision 5 and the Company's `default_selling_terms`.
- Doctype defaults: `fortnightly_uplift_percent` 30, `weed_control_rate_per_square_metre` 0.58.
- Onboarding Step **Set customer defaults** in the module onboarding **Evergro setup**.

## Phases

### Phase 1: defaults, terms, quick entry and the guide step

- Build: the two patches, the doctype defaults, the Customer hook, the guide step and its check.
- Check automatically: `portal.tests.test_customer_defaults` (the patches fill only empty values and are safe twice; the quick entry address is Service) and `portal.tests.test_setup_guide` (the step ticks only when all defaults are set).
- Check by hand: migrate `evergro.local`; the Company shows Due on Receipt and Standard Quotation Terms, Residential shows Due on Receipt and Standard Selling, the Evergro workspace guide shows **Set customer defaults** ticked.

## Tests

- Unit: the patches on empty and on staff-set values, run twice; the quick entry address; the guide check.

## Out of scope

- Filling payment terms, price lists or territories on existing customers (production was done by hand on 2026-12-05).
- Changing the text of existing terms.

## Open questions

None. Decisions 1, 6, 8 and 9 were taken by the build agent and are rows in [the decisions file](../decisions-2026-12-02.md).

## Progress

- 2026-12-05: Spec written.
- 2026-12-05: **Phase 1 done.** `portal/services/customer_defaults.py` holds the values, the fill functions, the guide check `has_customer_defaults` and the quick entry hook; patches `set_customer_defaults` and `seed_standard_terms` call it. Doctype defaults 30 and 0.58. Onboarding Step **Set customer defaults** (Go to Page `app/company`) before **Invite your customers**; the guide also refreshes when a Customer Group, Selling Settings, Accounts Settings or Terms and Conditions is saved. Migrated `test-portal.local` and `evergro.local`: both now have Due on Receipt on the Company and Residential, Standard Selling, South Africa, fetch payment terms on, uplift 30, weed rate 0.58, the two terms, and the step ticked; running both patches again on `evergro.local` changed nothing. Tests: `test_customer_defaults.py` 8 pass (the quick entry test fails with the hook line removed), `test_setup_guide.py` 20 pass. Screenshots `evergro-setup-guide-desk-light/-dark.webp` retaken (1280 px, Chromium) and `docs/guides/set-up-a-new-site.md` has step 11. Changed from the plan: Decision 7 needed no code; the check of Make customer is the existing `lead_customer.make_service_address`. Decisions #192 to #195. The full backend suite (887 tests) found one effect: with Due on Receipt on the Company, a new Sales Invoice gets its due date from the terms, so the test helper `payment_utils.make_invoice` now gives its own payment schedule with the due date it asks for (subscription invoices already set theirs from the billing day, spec 016). `test_payments.test_download_returns_the_invoice_pdf` fails on `test-portal.local` with wkhtmltopdf "HostNotFoundError"; it fails the same with the Company and group payment terms and selling terms cleared, so it is the server, not this spec.
