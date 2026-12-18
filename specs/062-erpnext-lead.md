# Standard ERPNext Leads instead of CRM Leads

Date: 2026-12-18
Status: **In progress.** Branch `feat/062-erpnext-lead`, made from `feat/061-customer-journey`.

## Problem

Every offer, referral, waitlist and contact form request makes a Frappe CRM `CRM Lead`, and a hand-built service (`lead_customer.py`) turns it into a Customer. ERPNext cannot quote a `CRM Lead` and cannot convert one, so a quote to a lead is impossible, and the office keeps a second lead list next to ERPNext's own.

## Goal

Leads behave like standard ERPNext Leads (owner decision, 2026-12-18). A request makes an ERPNext `Lead`. A quote can go to a Lead. When the Lead accepts, ERPNext makes the Customer, links the Address and Contact and marks the Lead Converted. This app no longer reads or writes `CRM Lead`, `CRM Lead Status`, `CRM Lead Source` or `FCRM Note`.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Doctype | ERPNext `Lead` (module CRM). Fields used: `first_name`, `last_name`, `company_name`, `email_id`, `mobile_no`, `source` (Lead Source), `status`, `city`, `campaign_name`, `lead_owner`, `notes` (child `CRM Note`) |
| 2 | Waitlist status | A Property Setter on `Lead-status-options` adds `Waitlist` (fixture, so it ships). ERPNext's `set_status` only rewrites a lead that has a lost quotation, an opportunity, a quotation or a customer, so `Waitlist` survives a save |
| 3 | Notes | The Lead `notes` table, not `FCRM Note`. A row has `note`, `added_by`, `added_on` and no title, so a note starts with its title in bold. Nothing reads a note's title back: the offer a lead asked for is the Lead's standard `campaign_name` |
| 4 | Source | The standard Lead Source records `Offer page`, `Referral`, `Website contact form`, made when missing |
| 5 | Dedupe | `lead_party.find_lead` matches a person by `mobile_no`, `phone` or `email_id`, as `referral_signup.find_lead` did. ERPNext's own check (`allow_lead_duplication_based_on_emails` is off) would refuse a second lead with the same email, so a match is always reused |
| 6 | Address | Linked to the Lead through the standard Address `links` table (Dynamic Link), as for a CRM Lead. ERPNext's Customer copies the link to the Customer on conversion |
| 7 | Customer from a Lead | Always ERPNext's own code: Quotation `_make_customer` (a quote to a Lead) or `erpnext.crm.doctype.lead.lead._make_customer`. The Customer is inserted with `lead_name`, and ERPNext's Customer controller then links the Lead's Address and Contact, repoints the Lead's quotations and sets the Lead to Converted. Our code adds only the Residential group, the Service address type, the readable name (spec 022) and the Contact link to the portal login |
| 8 | Customer group | `Selling Settings.customer_group` is set to `Residential` (config, filled only while it is still the root group), so ERPNext's mapping needs no code of ours |
| 9 | Customer name | `name_customer` reads the street and city of the Address linked to the Lead when the Customer has a `lead_name`, so a converted lead gets the same code as before (`FN5235SV`) |
| 10 | Quote accept | `quote_accept` already calls ERPNext's `_make_customer(quotation)` before it makes the Sales Order or the Subscription. For a quote to a Lead that call makes the Customer, so a maintenance (Subscription) quote and a once-off quote both convert the Lead at accept. Verified in the tests |
| 11 | Staff quote | **Make maintenance quote** on an Address works for an Address linked to a Customer or to a Lead. For a Lead it makes the quote with `quotation_to = "Lead"`. **Make customer** stays for staff who want the Customer first |
| 12 | Customer Referral | New field `lead` (Link Lead) replaces `crm_lead` (Data). `crm_lead` stays, read only and hidden, until a later spec removes it, so no data is lost |
| 13 | Migration marker | A read-only custom field `custom_crm_lead` (Data, unique) on Lead holds the name of the CRM Lead it was copied from. The patch skips a CRM Lead whose name is already there, so it is safe to run twice. CRM records are never changed or deleted |
| 14 | Status mapping | CRM `New` to `Lead`, `Contacted` to `Open`, `Nurture` and `Qualified` to `Interested`, `Waitlist` to `Waitlist`, `Converted` to `Converted`, `Unqualified` and `Junk` to `Do Not Contact`. Any other status goes to `Open`. A converted lead whose Address has a Customer links to it through `Customer.lead_name` |
| 15 | Messages and WhatsApp | `lead_messages` runs the Notification methods on the ERPNext Lead (`email_id`). `message_whatsapp` reads `mobile_no` of the Lead and logs against `Lead` |
| 16 | freepbx | Not touched here. `freepbx` `parties.py` and `mirror.py` already handle both lead types. Removing their CRM-only code is a later change in that repo, after this migration has run on production |
| 17 | Frappe CRM app | Stays installed and untouched. Staff stop using `/crm`. Uninstalling it is a later decision |

## Data

- Property Setter `Lead-status-options` (fixture). Adds `Waitlist`.
- Custom field `Lead-custom_crm_lead` (Data, read only, unique, hidden in the form's side bar). Fixture.
- `Customer Referral.lead` (Link Lead, read only). `crm_lead` stays, hidden.
- Patch `migrate_crm_leads_to_erpnext_leads`: for each CRM Lead not yet copied it inserts a Lead (status, source, owner, email, phone and organization mapped; `campaign_name` from the newest `Offer: <slug>` note), copies each `FCRM Note` into the Lead `notes` (title in bold, original `creation` as `added_on`) and the lead's assignment. It then adds a `Lead` Dynamic Link beside the old `CRM Lead` link on every Address and Contact, fills `Customer Referral.lead`, and links a converted lead to its Customer (`Customer.lead_name`). It prints a summary of counts. Resume-link Comments are not copied: a person gets a new link.
- Patch `set_residential_customer_group` fills `Selling Settings.customer_group`.
- Patch `make_waitlist_lead_status` (existing, CRM) becomes a no-op marker so it stays in `patches.txt`.
- `data-model.md` lists the above and drops the CRM rows.

## Phases

Each phase is one slice that runs and shows.

**P1. Data and the helper behind the existing callers.** Build the Property Setter, the custom fields, `Customer Referral.lead`, `Selling Settings` default and `portal/services/lead_party.py` (`find_lead`, `make_lead`, `add_note`, `set_waitlist`, `link_address`, `get_campaign`). `naming.name_customer` reads the lead address. Auto: unit tests of `lead_party` (dedupe by phone and email, source made once, note appended, waitlist status survives a save, Address link, customer naming from the lead). Hand: in Desk, make a Lead, set status Waitlist and save; it stays Waitlist.

**P2. Intake paths make ERPNext Leads.** Offer waitlist and quote request (`offer_quote`, `offer_property`), the contact form, referral sign-up and offer sign-up call `lead_party`. Sign-up converts through ERPNext's `_make_customer`. Auto: waitlist makes a Lead with `Waitlist` status and a note; the contact form makes a Lead and the message is a Lead note; referral sign-up makes a Pending referral with `lead` filled; sign-up makes a Customer with the Address and Contact linked and the Lead Converted. Hand: submit the contact form and an offer waitlist on `evergro.local` and read the Leads in Desk.

**P3. Quote to a Lead and the automatic Customer at accept.** `property_quotation.make_quotation` accepts an Address linked to a Lead; the Quotation scripts and Notifications that assumed `quotation_to = Customer` read `party_name` and `customer_name` for either. Auto: a quote to a Lead is accepted on the quote link; the Sales Order and the Subscription belong to a new Customer; the Address and Contact link to it; the Lead is Converted. Hand: on a test Lead press **Make maintenance quote**, open the quote link, accept, and see the Customer in Desk.

**P4. Waitlist, area open, resume link and lead messages read ERPNext Leads.** `waitlist.get_waiting_properties`, `area_open`, `resume_link`, `lead_messages`, `message_whatsapp`, the Waitlist by area report, Number Card and Dashboard Chart, and `/app/lead` links. Auto: waitlist report counts, a zone covering waiting leads makes the ToDo, approve sends the messages (dry run), a resume token opens the price. Hand: open the Waitlist by area report.

**P5. Migration patch.** `migrate_crm_leads_to_erpnext_leads`, tested on a throwaway site with about 30 CRM Leads of every status. Auto: counts of Leads, notes, links and Customers match; a second run changes nothing. Hand: read the log of the patch and open three migrated Leads.

**P6. Remove the CRM dependency.** The contact form no longer refuses when CRM is absent, the `CRM Lead` naming hook and `name_crm_lead` go, tests and the e2e seed use Leads, CRM-only code is deleted, docs and the architecture tree are updated. Auto: `grep -r "CRM Lead\|FCRM" portal` finds only the patch and `Customer Referral.crm_lead`. Hand: the offer, contact and referral flows still work with the CRM app uninstalled on a throwaway site.

## Tests

- `portal/tests/test_lead_party.py` (P1), updated offer, contact, referral and sign-up tests (P2), `test_property_quotation.py` and a quote-to-Lead accept test (P3), the waitlist, area open and resume tests (P4), `test_migrate_crm_leads.py` (P5, runs the patch twice on seeded CRM Leads when the CRM app is installed).
- Customer-visible: offer waitlist makes a `Lead` with status `Waitlist` and a note; quote to Lead then accept makes the Customer, Contact and Address links; contact form makes a Lead; referral sign-up records a Pending referral on the Lead.
- v15 and v16 safe: `IntegrationTestCase`, `order_by` on every ordered query.

## Out of scope

- freepbx and frappe_paystack changes (Decision 16). What freepbx needs: nothing now. `parties.py` and `mirror.py` already resolve both `Lead` and `CRM Lead`. After production has migrated, remove the CRM Lead branch in a later freepbx change.
- Uninstalling Frappe CRM, deleting CRM Leads or FCRM Notes, ERPNext Opportunities and Prospects.
- Production deploy and writes.

## Open questions

1. Should `Unqualified` and `Junk` go to `Do Not Contact` (assumed) or stay `Open`? Kept as in Decision 14 until the owner says.
2. Does the owner want the lead's CRM Calls (freepbx) re-pointed? They are freepbx records and stay on the CRM Lead until the freepbx change.

## Progress

- 2026-12-18: spec written. No code changed.
