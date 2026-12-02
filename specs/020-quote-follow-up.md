# Quote follow-up

Date: 2026-12-01
Status: **Done (2026-12-01).** Owner decisions of 2026-12-01 are in the table. Roadmap workstream 5, order item 13.

## Problem

A quote that gets no answer is forgotten. The office has no reminder to phone the customer, and the customer gets nothing after the first email.

## Goal

While a Quotation is Open, on days 3, 7 and 14 after its date, the call centre agent gets a ToDo to phone the customer and the customer gets a short, friendly email with the quote PDF attached. A quote that is ordered, lost or expired gets nothing more.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Who gets what | On each of days 3, 7 and 14, both: a ToDo for the agent and an email for the customer (owner, 2026-12-01) |
| 2 | The customer email | Three standard ERPNext `Notification` records, event **Days After**, date field `transaction_date`, channel Email, recipient the quotation's `contact_email`, the quote PDF attached. Condition `doc.docstatus == 1 and doc.status == "Open"`, so a quote that is ordered, lost, expired, cancelled or still a draft is skipped (Frappe sets `status` itself). No code |
| 3 | The ToDo | A Notification cannot make a ToDo. Its channels are Email, Slack, SMS and System Notification, and System Notification only writes a bell entry to the Notification Log. Frappe's Assignment Rule fires on a document save, not on an age. So a small daily job, `portal.services.quote_follow_up.assign_follow_ups`, makes the ToDo. It asks Frappe for the documents of the three Notifications (`Notification.get_documents_for_today`), so the days and the Open condition have one owner: the Notification. It adds no days or condition of its own |
| 4 | The agent (changed 2026-12-02) | The ToDo goes to the Quotation's open assignee, else the agent who made it (its owner), else the setting below. Administrator, Guest and disabled users are skipped, so a portal quote (made by Administrator) uses the setting. Before this the setting was the only source. A setting, **Quote follow-up agent** (Link User) in `Evergro Portal Settings`. Nothing is hard-coded and no fixture names a user. When it is empty and a quote is due, the job writes an Error Log and makes no ToDo, so the gap is seen. Emails go out either way |
| 5 | Twice a day | The ToDo is made once for each quote and Notification: a ToDo whose description names the quote and the day is not made again. The job is safe to run twice |
| 6 | Why the portal ships it | The portal is the only Evergro app installed for customer-facing ERPNext behaviour (frappe_paystack is a payment app, freepbx a phone app). Global rule: fixtures live in an app, not set by hand. So the Notifications are fixtures of the portal, `portal/fixtures/notification.json` |
| 7 | Email wording | Plain English, short, from Evergro. It gives the quote number, the total, and the phone and WhatsApp numbers from the Company, like the Support tab. Replies go to the sender address of the outgoing Email Account (a Notification has no reply-to field). No coloured block, so there is nothing for a dark mode to recolour; the site's `standard.html` already asks for light colours only (`0d61a1c`) |
| 8 | Why a ToDo and not a Notification Log | The agent's Desk to-do list is where they work. It also closes when done, which a bell entry does not |

## Data

- Custom fields: none.
- Doctype field: `Evergro Portal Settings.quote_follow_up_agent` (Link User).
- Fixtures: three `Notification` records, **Quote Follow-up Day 3**, **Day 7** and **Day 14**.
- Hook: one daily scheduled event.

## Phases

### Phase 1: the whole slice

- Build: the setting, the three Notifications, the daily job, a short staff guide.
- Check automatically: the fixtures load; the conditions select only Open quotations of the right age; the job makes one ToDo for the agent and none twice; no agent set logs an error; the rendered emails hold the quote number and the contact details; the messages have no background colour without a gradient.
- Check by hand on `evergro.local`: render each email with `frappe.render_template`. Do not send.

## Tests

`portal/tests/test_quote_follow_up.py`.

## Out of scope

- Following up Leads and Opportunities (roadmap 5.3).
- A reply-to field on Notification.
- A link in the email to accept the quote (the quote link page is planned in `evergro_core`).

## Open questions

None.

## Production steps after deploy

1. In Desk, open **Evergro Portal Settings** and set **Quote follow-up agent** to Gomolemo Msayi's user (`gomolemom@landscapers.evergro.co.za`, found on production 2026-12-01, enabled, roles Sales User, Sales Manager).
2. Check that the three Notifications are enabled and that the Company has **Phone No** and **WhatsApp number** filled.
3. Check that the default outgoing Email Account is the address replies should reach.

## Progress

- 2026-12-01: Spec written.
- 2026-12-01: Phase 1 done. Fixtures `portal/fixtures/notification.json`, the setting, `portal/services/quote_follow_up.py` and the daily hook, the guide `docs/guides/follow-up-open-quotes.md`. 8 tests in `test_quote_follow_up.py` pass on `test-portal.local`, with the fixtures, patches, dark mode, notifications, support and boot modules. The full-suite run hung (a database wait, 1 minute of CPU in 35), so it was stopped and the related modules run one by one. Both sites migrated. Gomolemo's user exists on production (read only check): Gomolemo Msayi, enabled, System User, Sales User and Sales Manager.
- Rendered on `evergro.local` with a test quote (rolled back, nothing sent):

```
Day 3. Subject: Your Evergro quote SAL-QTN-2026-00001
Hi Thandi Nkosi,
Thank you for asking us for a quote. We hope it is what you were looking for.
Your quote SAL-QTN-2026-00001 is R 450.00 and the PDF is attached.
If you have any questions, or would like a different size or day, just tell us and we will sort it out.
You can reply to this email, call us on 082 925 4447 or WhatsApp us on 27829254447.
Evergro

Day 7. Subject: Any questions about quote SAL-QTN-2026-00001?
Hi Thandi Nkosi,
We are checking in on the quote we sent you last week.
Your quote SAL-QTN-2026-00001 is R 450.00 and the PDF is attached.
Is there anything we can explain or change? We are happy to adjust it for you.
You can reply to this email, call us on 082 925 4447 or WhatsApp us on 27829254447.
Evergro

Day 14. Subject: Your Evergro quote SAL-QTN-2026-00001 is still open
Hi Thandi Nkosi,
A last note from us about the quote we sent you two weeks ago.
Your quote SAL-QTN-2026-00001 is R 450.00 and the PDF is attached.
If you would still like us to look after your garden, let us know and we will book you in. If not, no problem at all.
You can reply to this email, call us on 082 925 4447 or WhatsApp us on 27829254447.
Evergro
```

- Change from the plan: none.
