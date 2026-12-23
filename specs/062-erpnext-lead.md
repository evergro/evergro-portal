# Standard ERPNext Leads instead of CRM Leads

Date: 2026-12-18
Status: **Built on `feat/062-erpnext-lead` (made from `feat/061-customer-journey`), tested on dev and on a test site. Not deployed. The owner runs the production steps below.**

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
| 4 | Source | The Lead Source is the Campaign's name for a lead from an offer page (referral included), `Website contact form` for the contact form; made when missing. Changed 2026-12-22 from the channel `Offer page` (patch `name_lead_sources_after_campaigns`) |
| 5 | Dedupe | `lead_party.find_lead` matches a person by `mobile_no`, `phone` or `email_id`, as `referral_signup.find_lead` did. ERPNext's own check (`allow_lead_duplication_based_on_emails` is off) would refuse a second lead with the same email, so a match is always reused |
| 6 | Address | Linked to the Lead through the standard Address `links` table (Dynamic Link), as for a CRM Lead. ERPNext's Customer copies the link to the Customer on conversion |
| 7 | Customer from a Lead | Always ERPNext's own code: Quotation `_make_customer` (a quote to a Lead) or `erpnext.crm.doctype.lead.lead._make_customer`. The Customer is inserted with `lead_name`, and ERPNext's Customer controller then links the Lead's Address and Contact, repoints the Lead's quotations and sets the Lead to Converted. Our code adds only the Residential group, the Service address type, the readable name (spec 022) and the Contact link to the portal login |
| 8 | Customer group | `Selling Settings.customer_group` is set to `Residential` (config, filled only while it is still the root group), so ERPNext's mapping needs no code of ours |
| 9 | Customer name | `name_customer` reads the street and city of the Address linked to the Lead when the Customer has a `lead_name`, so a converted lead gets the same code as before (`AB1234CD`) |
| 10 | Quote accept | `quote_accept` already calls ERPNext's `_make_customer(quotation)` before it makes the Sales Order or the Subscription. For a quote to a Lead that call makes the Customer, so a maintenance (Subscription) quote and a once-off quote both convert the Lead at accept. Verified in the tests |
| 11 | Staff quote | **Make maintenance quote** on an Address works for an Address linked to a Customer or to a Lead. For a Lead it makes the quote with `quotation_to = "Lead"`. **Make customer** stays for staff who want the Customer first |
| 12 | Customer Referral | New field `lead` (Link Lead) replaces `crm_lead` (Data). `crm_lead` stays, read only and hidden, until a later spec removes it, so no data is lost |
| 13 | Migration marker | A read-only custom field `custom_crm_lead` (Small Text) on Lead holds the names of the CRM Leads it was copied from, one a line (two CRM Leads with one email become one Lead, because ERPNext allows one Lead for an email). The patch skips a CRM Lead whose name is already listed, so it is safe to run twice. CRM Leads and their notes are never changed or deleted; Communications and Comments of a lead are copied to the Lead, the originals stay |
| 14 | Status mapping | CRM `New` to `Lead`, `Contacted` to `Open`, `Nurture` and `Qualified` to `Interested`, `Waitlist` to `Waitlist`, `Converted` to `Converted`, `Unqualified` and `Junk` to `Do Not Contact`. Any other status goes to `Open`. A converted lead whose Address has a Customer links to it through `Customer.lead_name` |
| 15 | Messages and WhatsApp | `lead_messages` runs the Notification methods on the ERPNext Lead (`email_id`). `message_whatsapp` reads `mobile_no` of the Lead and logs against `Lead` |
| 16 | freepbx | Not touched here. `freepbx` `parties.py` and `mirror.py` already handle both lead types. Removing their CRM-only code is a later change in that repo, after this migration has run on production |
| 17 | Frappe CRM app | Stays installed and untouched. Staff stop using `/crm`. Uninstalling it is a later decision |

## Data

- Property Setter `Lead-status-options` (fixture). Adds `Waitlist`.
- Custom field `Lead-custom_crm_lead` (Small Text, read only). Fixture.
- `Customer Referral.lead` (Link Lead, read only). `crm_lead` stays, hidden.
- Patch `migrate_crm_leads_to_erpnext_leads`: for each CRM Lead not yet copied it inserts a Lead (status, source, owner, email, phone and organization mapped; `campaign_name` from the newest `Offer: <slug>` note), copies each `FCRM Note` into the Lead `notes` (title in bold, original `creation` as `added_on`) and copies the lead's Comments and Communications without running hooks (so the area-open "told" marker and the emails stay with the lead, and nothing is sent). The CRM lead's owner becomes `lead_owner`; ToDo assignments are not copied. It then adds a `Lead` Dynamic Link beside the old `CRM Lead` link on every Address and Contact, fills `Customer Referral.lead`, and links a converted lead to its Customer (`Customer.lead_name`). It prints a summary of counts. Resume-link Comments are not copied: a person gets a new link.
- Patch `set_residential_customer_group` fills `Selling Settings.customer_group`.
- Patch `make_waitlist_lead_status` (existing, CRM) is now empty so it stays in `patches.txt` and a site that ran it is unchanged. The migration patch makes the marker field and the Waitlist status itself, because fixtures are synced after patches.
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

## Production steps (owner)

1. Back up: on the server run `bench --site erp.landscapers.evergro.co.za backup --with-files`, or `create-site`'s own backup, and copy it off the server. Note the counts: `select count(*) from \`tabCRM Lead\`; select count(*) from \`tabFCRM Note\` where reference_doctype = 'CRM Lead'; select count(*) from tabLead`.
2. Push the branch and merge it; build the image and deploy as in the global rules. The `create-site` job migrates, and the patches run in this order: `set_residential_customer_group`, `migrate_crm_leads_to_erpnext_leads`. Read the line `migrate_crm_leads_to_erpnext_leads: {...}` in `docker compose logs create-site`.
3. Check: Lead count = old Lead count + `copied` (merged leads add none); `custom_crm_lead` is set on every copied Lead; every `FCRM Note` of an existing CRM Lead is a row in a Lead's notes; the waitlist (Desk > Lead, Status Waitlist) shows the same people as CRM did; `/app/report/Waitlist%20by%20area` shows the same areas; open three converted leads and see their Customer.
4. Switch the Notifications **Enquiry Received** and **Waitlist Joined** on again only if they were on: the migrate replaces the two Notification records, which are off in the fixture.
5. Rollback: the patch never changes a CRM record, so nothing in CRM needs undoing. To go back, deploy the previous image (it reads CRM Leads again) and, if the Leads must go, delete the Leads that have `custom_crm_lead` set (their notes go with them) and clear `Customer.lead_name` for the Customers it set. Restoring the backup is the last resort.

## Out of scope

- freepbx and frappe_paystack changes (Decision 16). What freepbx needs: nothing now. `parties.py` and `mirror.py` already resolve both `Lead` and `CRM Lead`. After production has migrated, remove the CRM Lead branch in a later freepbx change.
- Uninstalling Frappe CRM, deleting CRM Leads or FCRM Notes, ERPNext Opportunities and Prospects.
- Production deploy and writes.

## Open questions

1. Should `Unqualified` and `Junk` go to `Do Not Contact` (assumed) or stay `Open`? Kept as in Decision 14 until the owner says.
2. Does the owner want the lead's CRM Calls (freepbx) re-pointed? They are freepbx records and stay on the CRM Lead until the freepbx change.

## Progress

- 2026-12-18: spec written. No code changed.
- 2026-12-18 (P1): Property Setter `Lead-status-options` (Waitlist), custom field `Lead-custom_crm_lead`, `Customer Referral.lead`, `lead_party.py`, `name_customer` reads the Address of the Lead, patch `set_residential_customer_group`. **Changed from the plan:** the field is Small Text, not unique, because ERPNext allows one Lead for an email, so two CRM Leads with one email become one Lead and both names are listed. Selling Settings must be saved as a document (not set with `set_single_value`) or ERPNext keeps the old default group (found by the sign-up tests failing).
- 2026-12-18 (P2): offer request, waitlist, contact form, referral sign-up and offer sign-up make Leads through `lead_party`. The offer a lead asked for is the Lead's `campaign_name`, so a staff quote finds its campaign without reading a note title. Sign-up converts through ERPNext's `create_customer_from_lead`. The contact form no longer refuses when CRM is absent.
- 2026-12-18 (P3): `property_quotation.make_quotation` quotes the Customer, else the Lead. `quote_accept` already called ERPNext's `_make_customer` for every quote, so accepting a quote to a Lead made the Customer, Contact and Address links, marked the Lead Converted and repointed the quote; this was checked by `test_lead_quote.py` (a once-off quote and a staff maintenance quote with a Subscription). Staff **Start subscription** on a Lead quote makes the Customer the same way. The quote Notifications read `contact_email`, which ERPNext copies from the Lead, so they work for a Lead unchanged.
- 2026-12-18 (P4): waitlist, area open, resume link, lead messages, WhatsApp log, Waitlist by area report, the Waitlist Leads card and chart, the zone map link and the two Notifications read Leads. The dashboard files got a newer `modified` stamp, which Desk needs to reload them.
- 2026-12-18 (P5): `crm_lead_migration.py` and the patch. On `evergro.local` (25 CRM Leads, 259 FCRM Notes of which 22 point at CRM Leads that no longer exist): 25 copied, 237 notes copied, 11 links added, 3 customers linked, 1 referral; run again: nothing changes. On `test-portal.local` with 30 seeded CRM Leads of every status (29 copied, 1 merged by email, 3 converted with Customers, 3 waitlist with Addresses, notes and comments): second run `already_copied` 45, no new Lead, note, comment or link. The throwaway site could not be made (no MariaDB root password for the agent), so `test-portal.local`, a disposable copy of dev, was used.
- 2026-12-18 (P6): the CRM naming hook, `name_crm_lead` and the `FCRM Note` and `CRM Lead` reads are gone from the services; only the migration, the old patches, `Customer Referral.crm_lead` and tests of the migration name CRM. Docs, `README.md`, `ARCHITECTURE.md` and `data-model.md` updated.
- **For freepbx (not changed here):** `parties.py` and `mirror.py` already handle `Lead` and `CRM Lead`, so nothing breaks. After production has migrated, a later freepbx change can drop the CRM Lead branch and the `CRM Call Log` link of migrated leads (Open question 2).
- 2026-12-18 (final, lane 6c): the full backend suite is clean on test-portal.local after the fixes listed in spec 061's progress. `bench --site evergro.local migrate` run twice leaves 25 Leads by status (12 Converted, 5 Waitlist, 9 Lead, 4 Open, 2 Interested, 1 Opportunity) and 241 Lead notes unchanged. Desk: the Waitlist Leads card (5) equals the Lead list filtered to Waitlist. Nothing was written to production.
- 2026-12-22 (QA round 2, branch `fix/qa-round-2`): Lead source is the Campaign name; `find_lead` matches a phone in any form (0821234567, 27821234567, +27821234567); a waiting lead keeps the campaign of its first request (a later offer only adds a note); a waiting lead who submits a pin inside an open zone becomes `Open`; the area-open preview and send list one person once even with two leads (the twin is marked told too). Patch `name_lead_sources_after_campaigns`, safe to run twice: on dev it maps LD-NM0000JO, LD-QC0021JO, LD-NM0000GA (Spring special), LD-NM0000GE (Refer a friend) and LD-NM0000GP (Standard prices); a lead with no known campaign stays `Offer page` and is printed. Duplicate leads that already exist are not merged (owner's decision). Rule 2 of the investigation (waitlist per Address) is not done: open question for the owner, default is the lead status.
