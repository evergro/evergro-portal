# Branded emails, staff signatures and WhatsApp messages with buttons

Date: 2026-12-22
Status: **Built and merged locally 2026-12-22, not deployed (new messages are off).**

## Problem

Only the Portal Invite has the Evergro header and footer; every other email is plain text on white, and the welcome hides the login and the referral offer in paragraphs. Only two staff members have an email signature. WhatsApp messages are one plain paragraph with a link, and no WhatsApp follows up a quote.

## Goal

Every email looks like Evergro sent it: header, the message, the sender's card, footer. Every staff member's emails are signed the same way. A customer answers a WhatsApp by tapping a button, and that answer reaches the quote and the right person.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the header and footer live | `templates/emails/standard.html`, which wraps every email of the site. Records hold only the wording. Content that carries its own Evergro header, team card or footer (old production templates, `frappe_paystack`, a staff signature) loses them and gets the shell's (owner, 2026-12-23: one design). Quoted history is not touched |
| 2 | Look | The production Portal Invite: dark green header with the white icon left and the white wordmark right, yellow line, white body, grey sender card, dark green footer, yellow line. Images come from the portal's own assets, dark mode safe |
| 3 | Sender card | "EL, The Evergro Landscapers team, Your Friendly Neighbourhood Landscapers" by default. A quote follow-up shows the person who made the quote (`get_quote_sender`) |
| 4 | Staff signature | Ntando's production signature is the template: initials circle, full name, "Client Services \| Evergro Landscapers", website, footer. Everyone has the same title (owner). The title is a setting, **Staff signature title**, default "Client Services". It is stored in the standard `User.email_signature`, filled when empty and never written over |
| 5 | Invite | No card step. The portal asks for the card after login (spec 064) |
| 6 | Welcome | Has a login button and a Tell a friend block with its own button |
| 7 | Call to action | One main button wherever the customer has something to do or see. A message with nothing to do says so |
| 8 | Follow-up days | Email and WhatsApp both on days 1, 3 and 7 (owner, 2026-12-22), as spec 035 has it |
| 9 | Follow-up WhatsApp | Shorter and more personal than the email, signed by the same person. Buttons: view the quote (link), change something (opens a WhatsApp Flow), not now (offers the decline reasons the quote page has) |
| 10 | After a button | A change request goes to the person who made the quote as a ToDo with the customer's words. A decline uses `quote_decline.decline`. Any answer stops the later follow-ups, email and WhatsApp |
| 11 | Other WhatsApp messages | The link becomes a button with a clear label. The footer is "From your friendly neighbourhood landscapers", as production has |
| 12 | Works alone | The portal handles the replies itself. When `evergro_whatsapp` is installed its bot stays silent for a reply the portal handled |
| 13 | Shipped off | New templates are not submitted to Meta and new WhatsApp Notifications ship disabled, as in spec 061 |

## Data

`Evergro Portal Settings.staff_signature_title` (Data). No standard field holds a title for signatures; `Employee.designation` differs per person and the owner wants one title. Anything else a phase needs is added here and in `data-model.md` with its reason.

## Phases

1. **Shell and signatures.** Header, footer and sender card in `standard.html`; body blocks (summary box, steps, panel, second button); signature on User and backfill patch. Check: every shipped record renders with exactly one header and one footer; a signed Desk email has one footer.
2. **Email wording.** Every record uses the shell and blocks; invite without the card; new welcome; follow-ups on days 1, 3 and 7; update patch that keeps staff edits. Check: rendered file and screenshots for the owner.
3. **WhatsApp buttons.** Templates with link buttons and footers. Check: payload tests against Meta's documented format.
4. **WhatsApp quote follow-ups.** Days 1, 3 and 7, quick replies, Flow, reply handling. Check: simulated webhook tests for each button.

## Tests

Shell once-only rules, signature filled and never overwritten, patches twice safe and edits kept, payloads, replies matched to the right quote and phone, a reply from another number refused, opt-out respected, follow-ups stop after an answer.

## Out of scope

Submitting to Meta, production changes, `frappe_paystack` templates (their agent owns them; the shell wraps them).

## Open questions

None yet.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: Phase 1 built. Shell in `templates/emails/standard.html`, partials `evergro_sender_card.html` and `evergro_footer.html`, logic in `services/email_shell.py`; body blocks in `message_blocks.py`; signatures in `services/staff_signature.py` with patch `fill_staff_signatures`; own social icons. Screenshots of every email in `assets/068/shots/`. Changes from plan: the button colour is the header's dark green (#073b24); a signature is never rewritten after a name or title change (empty it and save to get a new one) and carries no copyright year; the Desk editor flattens any laid-out signature, so a `Communication` `before_insert` puts the stored layout back while its words are unchanged; the card of a quote's maker is offered by `get_sender_card(doc)` but no record calls it yet (Phase 2). The record **Portal Invite** is 427px wide on a 390px phone by its own layout, for Phase 2 to replace.
- 2026-12-22: `assets/068/render_emails.py` also renders every `frappe_paystack` customer email through the shell (read only); each of the 70 renders has one header, at most one sender card and one footer. On a 390px phone the full designs of `frappe_paystack`, like the Portal Invite, are 435px wide by their own layout.
- 2026-12-22: Phase 2 built: the wording of `assets/068/copy-deck.md` Part A is in every email record, with patch `send_branded_messages` for existing sites; every render is written out in `assets/068/rendered-emails.md`. Changes from the deck: the send-by-hand templates have no preheader, boxes or card (the Desk editor shows hidden text and breaks tables; the sender's signature brings the card and footer); subjects of Payment Failed, Visit Done and Visit Moved use `get_log_invoice` and `get_visit_day`, and Service Paused says "visits on hold" or "payment overdue", because a subject holds 140 characters; Service Paused follows the notice's title and the send-by-hand one `is_visit_hold_on`. "Sent via ERPNext" is off through System Settings **Disable Standard Email Footer**. The waitlist WhatsApp sentence in `lead_messages.py` still says "we visit when N are on the list". Production's Portal Invite matches no shipped text, so the patch leaves it: replace it by hand at deploy, with the owner's yes. `frappe_paystack`'s full designs stay 435px wide on a 390px phone.
- 2026-12-22: Phases 3 and 4 built on `feat/068-whatsapp-buttons`. Follow-ups go on days 1, 3 and 7 by owner decision, matching the email Notifications (not 3, 7 and 14).
- 2026-12-22: the follow-ups are a daily job that writes a Notification Log, because a WhatsApp Notification on the Quotation cannot choose the number or signer, keep the opt-outs or send only once. The WhatsApp Notification still sends, so its switch stays the owner's.
- 2026-12-22: an answered quote gets the standard Quotation status **Replied**. The email follow-ups and the phone tasks take only Open quotes, so they stop with no new field and no change to their records. The quote page, the plan upgrade and the Quotes Open card count Replied as open.
- 2026-12-22: a button is a fixed address plus one ending, so the ending is the link without the site, and a link to another site goes through a signed redirect (`portal.api.whatsapp.open_link`).
- 2026-12-22: marketing templates are sent only with `evergro_whatsapp` installed and the number not opted out. `waitlist_joined` is now Marketing.
- 2026-12-22: the hub asks `portal.services.whatsapp.replies.is_portal_reply` before it answers (`evergro_whatsapp`, branch `feat/portal-answers-quote-replies`). The PDF's file name is fixed (`Quote.pdf`).
- 2026-12-22: a typed answer needs no swipe. It counts when the newest message to that number is our question, under 24 hours old, once; thanks or an emoji is no answer. STOP, START, escalations, requests for a person and supplier or staff numbers stay the hub's.
- 2026-12-22: our messages carry the quote in `WhatsApp Message.label`, because Frappe CRM rewrites `reference_doctype` and `reference_name`.
- 2026-12-22: ERPNext `set_status` turned a submitted Replied quote back to Open, so `portal.overrides.quotation.EvergroQuotation` keeps it Replied.
- 2026-12-23: One header and footer everywhere. The owner saw emails with one logo and others with two, and different footers: the shell had its own design, and 19 of 90 emails (invoices, reminders, quotes, the invite) kept theirs. The shell now has the two-logo header and takes any other out (`email_design.py`). All 91 emails rendered on the copy of production have the same header and footer, letter for letter. The special offers email, which had a third design, also got them; its "stop" line stays. Long links wrap on a phone.
- 2026-12-24: On a phone, amounts, days and document numbers no longer break in two. The mail body breaks words anywhere, so a table squeezed its cells: summary values that are not a sentence keep to one line, and `services/email_shell.py` wraps days, document numbers and the office number as the email is built, because the Desk editor drops styles and no-break spaces. The till's pay link email now writes rand and the button like the rest. A referral link written out still wraps, as it is longer than a narrow line.
