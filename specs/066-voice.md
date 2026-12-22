# Customer message voice

Date: 2026-12-22
Status: **In progress** (owner request, 2026-12-22). Source: `voice-guide.md` with its Owner decisions, and `voice-audit-2026-12-22.md` (in `~/frappe-bench/.claude/status/`).

## Problem

The portal's messages read like a company mailer: "Your Evergro quote QTN-1", "Cancel any time", "Warm regards", "garden", "fortnightly", raw `R1250.0` values and a quote follow-up that reads like a robot. A welcome WhatsApp can say "Your first visit is on to be confirmed". The owner wants one voice: professional but warm, your friendly neighbourhood landscaper.

## Goal

Every message the portal owns follows the guide: email subject carries "Evergro Landscapers" and a reference the customer can see; "every two weeks" in sentences and "Biweekly" in titles; "yard" for a home and "property" for a business; no promise to cancel; money and dates written by one helper each; quote follow-ups read as a personal check-in from the person who made the quote.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Voice | Owner decisions at the bottom of the guide win over the guide's body (yard not garden, every two weeks not fortnightly, subject with "Evergro Landscapers" and a reference) |
| 2 | Subject | `Evergro Landscapers: <what> <reference>`. The reference is the quote, invoice or receipt number, or the visit date. A message about no document (invite, welcome, area opened, enquiry, waitlist, password and device) has none; the unit test lists them by name |
| 3 | Helpers | Jinja methods `get_money(amount)`, `get_first_name(full_name)` and `get_date_text(date)` (in `message_blocks.py`) replace raw values and `split(" ")[0]`. The Python senders already use `get_money` and `get_visit_date_text` |
| 4 | Quote follow-up sender | The person who made the Quotation (its owner) when that is an enabled staff user with a first name; else the Quote follow-up agent in Evergro Portal Settings; else "the Evergro team". `Administrator`, `Guest`, disabled and non-staff users do not count. A quote made by staff by hand has the staff member; one made by the sign-up flow or the portal (made as Administrator or a system user) has the agent, else the team. `quote_follow_up.get_quote_sender` is the one rule and is a Jinja method |
| 5 | From and reply-to | Not changed. A Frappe Notification takes one fixed sender for all documents and sets no Reply-To, so the follow-up is signed with the person's name and replies go to the site's outgoing mailbox (see Open questions) |
| 6 | Follow-up wording | Three different texts (first, second, last), each editable in Desk as before. First-person from the sender, one next step (the quote button), a polite closing question and no pressure. Staff-made quotes have the sender's first name; otherwise the text is "we" |
| 7 | Quote follow-up WhatsApp | A short personal text is written (see the rendered file) but not wired: no follow-up WhatsApp is sent today. Wiring it is a later step (Open questions) |
| 8 | Cancel | No message promises a cancel. The welcome says to contact us to stop a plan. The Plan Cancelled Notification, `service_cancelled` WhatsApp template and the cancel wording on the offer page and quote lines go; the 4 weeks' notice stays in the terms, worded "stop" |
| 9 | WhatsApp | The 18 templates are rewritten (17 after `service_cancelled` goes; `service_paused` is renamed `plan_paused`). None was submitted to Meta. A patch updates an existing dev or production record only when its text still equals the old shipped text, so staff edits stay |
| 10 | Shipped records | Notifications and Email Templates are still made only when missing. A patch rewrites a record only when its subject and body still equal the old shipped ones, so a record staff edited is never overwritten |
| 11 | In-app text | The audit's rewrites for the in-app sentences, which also feed the email paragraph and the WhatsApp `{{2}}` |
| 12 | Guard | A unit test fails when a shipped customer template holds a banned phrase or an email subject lacks "Evergro Landscapers" or a reference |

## Data

No new doctype or field. Jinja methods added in `hooks.py`.

## Phases

1. Helpers and the follow-up sender with tests. Check: `test_quote_follow_up_sender`.
2. Email Notifications and Email Templates rewritten, welcome fixes, update patch with tests (unedited updated, edited kept, twice safe).
3. WhatsApp templates and in-app texts.
4. Screens and docs: stale Cancel and Change plan copy, "Biweekly", yard and property.
5. Render every email with sample data into `rendered-portal-emails-2026-12-22.md`. The banned-phrase test.

## Tests

`test_quote_follow_up_sender`, `test_voice_templates` (banned phrases, subjects), `test_voice_patch`, the existing message tests updated, vitest for changed screen text.

## Out of scope

`frappe_paystack` emails and reminders, `evergro_whatsapp`, the phone assistant, the one-line-per-package quote redesign, submitting to Meta.

## Open questions

- Notice to stop a plan: the terms still say 4 weeks' written notice. Safer default: kept in the terms, not repeated in emails.
- From name and Reply-To of a follow-up: Frappe's Notification cannot set them per document. Safer default: the one sender of the site. A later option is a small send hook.
- The follow-up WhatsApp is written but not sent (no trigger exists). Safer default: not wired.
- The word for a business customer: "property" is used when the Quotation's customer group contains "Commercial". Safer default: "yard" otherwise.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: follow-up sender (Quotation owner, then Quote follow-up agent, then the team), `get_money`, `get_first_name`, `get_date_text`, `get_place_word` Jinja helpers; every email and WhatsApp text rewritten, with update patches that keep staff edits (`rewrite_messages_in_one_voice`, `rewrite_whatsapp_templates_in_one_voice`); Plan Cancelled email and `service_cancelled` removed, `service_paused` renamed `plan_paused`; welcome text fixed (no "Cancel any time", no visit date shown as "to be confirmed").
- 2026-12-22: in-app texts in `notification_events.py`, `billing_events.py`, `visit_changes.py`, the offer, quote and checkout screens and the docs reworded (no cancel promises, "yard", "every two weeks"). Rendered emails are in `.claude/status/rendered-portal-emails-2026-12-22.md`. Change from plan: the visit-day-change and offer-question wording changed only where the audit flagged it; the public website pages (`www/*.py`) were not touched.
