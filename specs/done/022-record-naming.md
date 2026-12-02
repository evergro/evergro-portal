# Record naming: customer code, leads and addresses

Date: 2026-12-01
Status: **Done (Phase 1, dev only).** Production renames wait for the owner. **Production renames: not planned (owner, 2026-12-01); the plan if asked is [spec 038](../038-production-go-live.md) Phase 6.**

## Problem

Staff name customers by hand with an 8-character code (`FN5235SV`), and new customers made in Desk or by the portal get `CUST-2026-00nnn`. Leads have two schemes, and an address name repeats its title, so a record is hard to find by its name (`~/frappe-bench/.claude/naming.md`).

## Goal

A new Customer, CRM Lead, ERPNext Lead or Address made on the site gets a readable name by the owner's rule, with no clash and without renaming anything that exists.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | The code (owner, 2026-12-01) | Letters 1 and 2: the first letters of the first and last word of the name for a person, or the first two letters of the name for a company or a one-word name. Digits 3 to 6: the street number from address line 1, padded with zeros to 4. Letters 7 and 8: the first two letters of the city. Example `FN5235SV` |
| 2 | `name` or a code field | The Customer's `name`, set once at creation through an `autoname` doc event, because 31 of 36 production customers already use the code as their name and a separate field would give two identifiers. It is safe with ERPNext: the name is set before insert, so every link (invoices, payments, Paystack mandate) points at the code from the start. Existing records are never renamed |
| 3 | When the code cannot be made | A customer needs a name and a city at creation (ERPNext's quick entry sends `address_line1` and `city` with the Customer). Without them the customer keeps ERPNext's standard naming. Assumed, confirm |
| 4 | Clashes (owner) | The digits change: the number goes up by one until the name is free, wrapping from 9999 to 0000. Each doctype is checked on its own |
| 5 | A street number longer than 4 digits, or none | The last 4 digits; `0000` when the line has no number. Assumed, confirm |
| 6 | Which number | The first number in address line 1 (`12 Oak Street` gives `0012`; `Unit 4, 12 Oak Street` gives `0004`). Assumed, confirm |
| 7 | Accents and symbols | Letters are reduced to A to Z (`É` becomes `E`); anything else is skipped |
| 8 | City or suburb | The `city` field, which holds the suburb on most South African addresses. Assumed, confirm |
| 9 | Customer counter | ERPNext's `autoname` runs first and uses a number from the `CUST-.YYYY.-` series, then the hook replaces the name. The series has gaps; nothing reads it. Accepted |
| 10 | Leads (owner, 2026-12-01) | Frappe CRM Leads are `CRM-LD-` plus the code, ERPNext Leads `LD-` plus the code. A lead has no address field, so the code reads `address_line1` and `city` set on the document by the code that makes it (the referral sign-up does); an ERPNext Lead also uses its own `city`. A lead made in the CRM screen without them keeps CRM's standard naming. Assumed, confirm |
| 11 | Addresses (owner) | `<address line 1> - <customer>`, for example `12 Oak Street - FN0012SV`, with `-1`, `-2` added when two clash. A plain hyphen rather than the en dash, so staff can type it. Only for an address linked to a Customer; others keep Frappe's standard name. `naming.md` warns that a street address in a record name is personal data in URLs and logs: the owner chose it anyway. Assumed (hyphen), confirm |
| 12 | Production | No production change. Existing customers, leads and addresses keep their names. Renames, if any, wait for the owner |

## Data

No new doctype or field. Three `autoname` doc events in `hooks.py` call `portal/services/naming.py`.

## Phases

### Phase 1: names for new records

- `portal/services/naming.py`: `get_code()`, `get_free_code()` and one `autoname` handler per doctype (Customer, CRM Lead, Lead, Address).
- Check: `bench --site test-portal.local run-tests --module portal.tests.test_naming`. By hand on `evergro.local`: Desk, new Customer with the quick entry address, see the code; its address is named `line 1 - code`.

## Tests

- `portal/tests/test_naming.py`: the code for a person, a company and a one-word name; padding, long numbers, no number, accents; a clash bumps the digits; Customer, CRM Lead, Lead and Address names; a record without the data keeps the standard name.

## Out of scope

- Renaming existing records (dev or production).
- Quotations, invoices and the other series (they stay as production names them).

## Open questions

- Decisions 3, 5, 6, 8, 10 and 11 are assumptions for the owner to confirm.

## Progress

- 2026-12-01: Spec written and Phase 1 built on `feat/022-record-naming`. Tests: `test_naming` 19 OK; full portal suite on `test-portal.local` 503 tests, only the known wkhtmltopdf host error. Hand check on `evergro.local`: a Customer from quick-entry data "Fikile Nkosi, 5235 ..., Silverton" became `FN5235SI` and its address `5235 ... - FN5235SI` (rolled back).
