# The customer journey: nobody has to phone us

Date: 2026-12-17
Status: **Draft** (master spec). Nothing is built. Each phase below gets its own sub-spec or Progress entry when it starts, and each phase stops for the owner's check.

## Problem

A lawn-maintenance customer can sign up through `/offer/<campaign>` without talking to anyone, but after that the journey goes quiet or sends them to the phone. The people we serve are a grandmother who is not sure what she agreed to, a parent with no time, a couple sharing the bills, and a child buying the service for a parent. They need every step explained in plain words, in the portal (the PWA), by email and by WhatsApp, and they need to change their own plan without a call.

What the code does today (checked 2026-12-17):

- **Events and channels.** Every in-app event goes through `notify()` in `portal/services/customer_notifications.py`. It writes a Notification Log per login and a push, and never a Communication. Email is a Communication only for invoices, receipts, dunning (off by default), card notices, the zone change notice (on the Address) and the Portal Invite (on the Customer, set-password link redacted, `send_recorded_email`). The per-channel switches are read with `notifications.is_message_allowed(customer, channel, kind)`, kinds `reminders`, `completed`, `invoices`, `promotions`, `referrals`.
- **No welcome.** After the first card and payment the customer gets the receipt and nothing that says when the first visit is, what happens next, or what the billing and cancel terms are.
- **No waitlist email.** Spec 027 makes a CRM Lead with status `Waitlist` and a staff ToDo when a Route Zone is saved over waiting people. The person gets a screen and nothing else. When we open their area nobody tells them.
- **No WhatsApp sender.** `frappe_whatsapp` is installed and production is linked to a test account with 13 approved templates (`~/frappe-bench/.claude/whatsapp-templates.md`), but no portal code sends a WhatsApp message. The business number is not registered with Meta yet.
- **Quote page.** `/quote/<name>?key=<key>` (`portal/services/quote_link.py`, `quote_accept.py`) lets a customer tick optional extras and accept, but not change package or frequency. The offer page can (spec 060 pills and the Weekly or Biweekly switch, `offer_pricing.get_packages`). A customer who wants Premium instead of Standard today needs a second quote emailed.
- **Self-service gaps.** Pause, change plan and cancel are phone calls.
- **CRM friction.** Frappe CRM is used only for leads, notes and calls. The lead does not carry the address or email, and is not linked to its Customer when it converts.
- **Quote follow-ups.** The three Notifications "Quote Follow-up Day 1, 3, 7" ship `enabled: 0` in `portal/fixtures/notification.json`.
- **PWA.** The manifest, service worker, VAPID push, the bell and `/portal/notifications` exist (specs 036, 044, 049).
- **Referral rules** (specs 010 and 032): the referrer gets 10% off per active friend, stacking to 100%, on standard visit lines only. The friend's first cut is free.

## Goal

A customer can go from "I saw an offer" to "my lawn is cut and paid for" and later to "I paused, changed or cancelled" without phoning anyone. At each step they get one short, warm message in the channels they allow that says what happened, what happens next and what to do if it was not them. Staff can build the same quote by hand that the customer sees on the page. Focus is lawn maintenance. One-off projects are out.

Tone: plain English, short, warm, like Naked Insurance. All text goes through `_()`.

## Decisions

All dated 2026-12-17 and made by the owner unless marked **assumed**. Assumed ones are listed in Open questions.

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Quote page switches plan and frequency | The quote page shows the three package pills and the Weekly or Biweekly switch like the offer page (spec 060), then the customer accepts. The accepted choice becomes the Subscription. No second quote email goes out. The page calls the same server pricing as the offer (`offer_pricing.get_packages`) for the quote's property, and accept stores the chosen package and frequency on the Quotation before `start_subscription` reads it |
| 2 | Staff build the same quote by hand | A **Plan options** button on the Quotation in Desk adds the three package lines and marks the recommended one. See Decision 3 for the data. The same function builds the quote the offer makes, so the offer and the hand-built quote cannot drift |
| 3 | How to model "one of a group" and "recommended" | **Add two custom fields on Quotation Item, not ERPNext `is_alternative` and not Item Variants.** See the evaluation below. Fields: `custom_choice_group` (Data, for example `plan`) and `custom_is_recommended` (Check). Lines in one group are mutually exclusive: the customer picks one, the others are dropped at accept. `custom_is_optional` stays for tick-extras and is not reused. Package Items stay Essential, Standard, Premium with qty set to visits a month, the lawn and paving slice lines and the `CHG-CALLOUT` top-up stay as spec 060 Decision 11 makes them |
| 4 | Keep Frappe CRM for now | The owner uses only leads, notes and calls, not the Deal pipeline or `/crm`. Fix the friction instead (Phase 4): a CRM Lead carries the address and email and links to its Customer at conversion |
| 5 | Dropping CRM is a later decision | Recorded in "Later decision: drop CRM" below. Not done in this spec. If done, do it on v15 and merge to both branches (v15 and v16) |
| 6 | Waitlist message | On join, send an email and a WhatsApp: we do not serve your area yet, how we decide to open it (a demand threshold read from a setting, not hard-coded), and your referral link (the referrer gets 10% off per active friend, the friend's first cut is free) |
| 7 | Area opening is approved by staff in a batch | When a Route Zone opens, a ToDo for staff lists who will get the message and has a **Send** button. After Send, each waiting person gets an email and a WhatsApp with a resume link `/offer/<campaign>?resume=<token>`. The link opens the offer with name, phone, email, the pin and the drawn shapes already filled in (the data is on the Address), shows the price so they can choose, add a card and pay. No message goes out without the staff tap |
| 8 | Welcome after the first card and payment | One email and one WhatsApp: the portal login and set-password link, the first visit date and what to expect, the billing and cancel terms, and the referral link. Reuse `send_recorded_email` so it is a Communication, and keep the set-password link redacted in the stored copy as the Portal Invite does |
| 9 | WhatsApp through the installed `frappe_whatsapp` | One sender, called from `notify()` in `customer_notifications.py`, the single choke point. It honours the customer's per-channel switch with `notifications.is_message_allowed`. Built against the test account and the template list in `~/frappe-bench/.claude/whatsapp-templates.md`. The owner registers the Meta business number in parallel (order item 17e). Events covered: waitlist, area opened, welcome, referral; visit tomorrow, on our way, done, skipped, rain delay; invoice with pay link, payment received, payment failed, card expiring; quote sent, quote accepted, plan or frequency changed, pause or cancel confirmed |
| 10 | Security line on every account-changing message | Every email or message that changes the account carries one line: "If this was not you, change your password or contact us." One shared template block holds the wording, so there is one place to edit. Proposed wording is below |
| 11 | Self-service pause, change plan and cancel | Short guided flows in the portal. Each shows the last bill date and ends with a confirmation message in every allowed channel. Cancel shows the pause alternative first and asks for a reason. Today these are phone calls |
| 12 | "What happens next" on Home | A timeline on the portal Home: enquiry, quote, sign-up, first visit, first invoice, with the current step marked. An enquiry-received confirmation goes out for the contact form and the offer page |
| 13 | Quote follow-ups on | Enable the Quote Follow-up Day 1, 3 and 7 Notifications in the fixture (Phase 9). They do not change the account, so they carry no security line |
| 14 | Messages are Communications where they are about a record | Waitlist, area opened and welcome are recorded on the Customer, Lead or Address so staff can see what the customer was told. WhatsApp sends are recorded in the `WhatsApp Message` doctype of `frappe_whatsapp` and are not copied again |

### Evaluation for Decision 3

Research of 2026-12-17: ERPNext 15.128 Quotation Item has `is_alternative` and `has_alternative_item`. It has no "optional" field, which is why the portal added `custom_is_optional` (the only custom field on Quotation Item today).

| Option | For | Against | Verdict |
| :--- | :--- | :--- | :--- |
| ERPNext `is_alternative` and `has_alternative_item` | Standard. Excluded from totals and handled by "Make Sales Order" (the buyer picks the alternative) | It pairs one main line with its alternatives, not three equal packages, and gives no recommended flag. An alternative is excluded from the quote total, so the PDF and the total on the quote would show only the main line. The package line has slice lines and a top-up beside it that would have to be alternatives too, and the pairing is per row, not per group | Reject as the group mechanism. Keep it in mind for sales-order handling |
| Item Variants (Item with attributes) | Standard | Essential, Standard and Premium are priced from the property's area through slice lines (`offer_pricing`), not from a variant's own price. A variant carries one rate. It would also need an Item Attribute for frequency | Reject, fits poorly |
| Custom group field (`custom_choice_group`) plus `custom_is_recommended` | Small. Mirrors `custom_is_optional`. One rule: one line per group is kept at accept. Staff see it in Desk. The quote total in the PDF can show the recommended option only | Two more custom fields to list in `data-model.md` | Choose. A custom field is allowed because no standard field holds a group and a recommended flag |

The recommended option's lines count in the quote total. The others are saved with the group name and a `custom_is_recommended` of 0, and are marked in the print format as "other options". Accept keeps the chosen group's lines and deletes the rest from the accepted copy (spec 053's amend flow, not an edit of a submitted quote).

### Facts to verify in Phase 0 of Phase 5

- A quote must be to a Customer today: `portal/services/property_quotation.py` always writes `quotation_to: "Customer"`, and `quote_portal.py` reads only `quotation_to: "Customer"`.
- Spec 035 Decision 9 says "a quote to an ERPNext Lead makes the Customer at accept (spec 028 Decision 5's service)". I could not find that in portal code. What exists is `_make_customer` imported from ERPNext in `portal/services/quote_accept.py`. For `quotation_to` "Lead" ERPNext's `_make_customer` calls `create_customer_from_lead` for the ERPNext Lead doctype, and looks up an existing Customer through the Customer's `lead_name`. The CRM Lead is a different doctype (`CRM Lead`), so a quote to a CRM Lead would not work through it. Verify before relying on it. Decision 4's fix (the lead links to its Customer at conversion, so the customer exists before the quote) removes the need.

### Proposed security line (shared block)

One Email Template block `account_change_security_line`, included by every message in Decision 10, with an English default:

> If this was not you, change your password in the portal or contact us on {{ phone }} or WhatsApp {{ whatsapp }}. We will sort it out straight away.

The phone and WhatsApp come from the Company (`phone_no`, `custom_whatsapp`) as spec 012 does. The WhatsApp version is shorter because templates have a character budget: "Not you? Change your password or message us. We'll fix it."

### Proposed wording of the key messages

Plain, warm and short. Staff edit them in Email Template and WhatsApp Templates, not in code.

- **Enquiry received:** "Thanks {name}. We have your request for a lawn quote and we will send your price within one working day. Nothing to do now."
- **Waitlist:** "Hi {name}. We do not cut lawns in {suburb} yet, so you are on our waitlist. We open a new area when {threshold} neighbours join, and {count} have so far. Share your link and you get 10% off for every friend who joins, and their first cut is free: {link}"
- **Area opened:** "Good news {name}. We now cut lawns in {suburb}. Your details are saved, so you can see your price, add a card and start in two minutes: {resume link}"
- **Welcome:** "Welcome to Evergro, {name}. Your first visit is {date}. We will message you the day before and when we are on our way. You pay monthly in advance by card on the {billing day}, and you can pause or cancel in the portal any time before your next bill. Log in here: {set-password link}. Share Evergro and save: {referral link}"

## Data

New custom fields, to be added to `specs/data-model.md` in the phase that creates each:

| Where | Field | Phase | Why no standard field works |
| :--- | :--- | :--- | :--- |
| Quotation Item | `custom_choice_group` (Data) | 5 | Nothing standard groups lines as "pick one" (Decision 3) |
| Quotation Item | `custom_is_recommended` (Check) | 5 | Nothing standard marks the recommended option |
| Evergro Portal Settings | `waitlist_demand_threshold` (Int) | 3 | A setting, not a hard-coded number (Decision 6) |
| Evergro Portal Settings | `whatsapp_quiet_hours_start`, `whatsapp_quiet_hours_end` (Time) | 8 | Open question 5 |
| Evergro Portal Settings | `cancel_notice_days` (Int) | 6 | Open question 4 |
| CRM Lead | `address`, `customer` (Link) | 4 | The lead must carry the address and link to its Customer. Check first whether CRM Lead already has `email` and the standard `converted` link before adding any |
| Customer | none | | The waitlist `resume` token is stored on the Address or a short-lived key table (Phase 4 decides; prefer the Frappe Document Share Key mechanism that the quote link already uses) |

New or changed records: Email Template block `account_change_security_line`; Email Templates and WhatsApp Templates in the table below; Notification fixture `enabled` flags; a ToDo type for "Open area" batches.

### WhatsApp templates to submit to Meta

Existing approved templates stay as they are (billing, card, overdue, pause). Do not edit an approved template in place. The list below is what the owner submits, in the order they are needed. Bodies are in `~/frappe-bench/.claude/whatsapp-templates.md`; this table adds the rows that file lacks.

| Template name | Use | Category | In the file today |
| :--- | :--- | :--- | :--- |
| `waitlist_joined` | Not in your area yet, how we open, your referral link | Utility | New |
| `area_opened` | We now serve your area, resume link | Marketing | New |
| `welcome` | After the first payment | Utility | New |
| `referral_reward` | A friend joined, your discount | Utility | New |
| `visit_tomorrow` | Day before | Utility | Row 1 |
| `visit_on_our_way` | Crew on the way | Utility | Row 2 |
| `visit_done` | Done, photos, rating | Utility | Row 3 |
| `visit_skipped` | We could not do the visit, and the new date | Utility | New |
| `visit_rain_delay` | Moved because of rain | Utility | New |
| `payment_link` | Invoice with pay link | Utility | Row 4 |
| `payment_received`, `payment_failed`, `card_expiring` | Reuse the approved `card_on_file_*` templates | Utility | Approved |
| `quote_sent` | Quote with link | Utility | New |
| `quote_accepted` | Thanks, what happens next | Utility | New |
| `plan_changed` | Plan or frequency changed, with the security line | Utility | New |
| `service_paused`, `service_cancelled` | Confirmation, with the last bill date and the security line | Utility | New |
| `enquiry_received` | Request received | Utility | New |

Meta decides the category; a message that reads as marketing is billed as marketing. `area_opened` and the waitlist referral line are marketing in practice, so honour the customer's `promotions` switch for them and send them only to people who consented when they joined the waitlist (POPIA).

## Phases

Order is by value. A phase is a thin slice through data, API, UI and test, and ends with something you can run. Do one phase, then stop.

### Phase 1: the shared message block and the welcome email

- Build: the `account_change_security_line` Email Template block; the welcome email, sent after the first card and payment with `send_recorded_email`, stored as a Communication on the Customer with the set-password link redacted; one patch that creates the template, safe to run twice.
- Check automatically: a test that the welcome is sent once after the first payment and not on the second; that the stored Communication holds no set-password link; that the security line comes from the one template.
- Check by hand: sign up through `/offer/<campaign>` on `evergro.local` with a test card, open the email in the Email Queue, read it against the proposed wording.

### Phase 2: WhatsApp sender in `notify()` for one event

- Build: a sender service that calls `frappe_whatsapp` for the welcome template through `notify()`, honouring `is_message_allowed` for the customer and kind; the test account only; send-failure logs an Error Log, does not break the Notification Log write.
- Check automatically: with the sender patched, `notify()` calls it once for an allowed customer and not when the switch is off; no message for a customer without a phone number.
- Check by hand: send the welcome to the owner's own number from the test account and see it arrive.

### Phase 3: waitlist email and WhatsApp

- Build: on join, the waitlist email and WhatsApp; the `waitlist_demand_threshold` setting and "n of N neighbours so far" computed per zone; the referral link in the message.
- Check automatically: join twice and get one message; the count text follows the setting; no message without consent.
- Check by hand: join the waitlist from a test address outside every zone and read both messages.

### Phase 4: area opens, staff batch, resume link; CRM lead fix

- Build: when a Route Zone covers waiting people, one ToDo for staff with the list and a **Send** button; Send emails and WhatsApps each person a resume link; `/offer/<campaign>?resume=<token>` prefills name, phone, email, pin and shapes from the Address and goes to the price. The CRM Lead carries address and email and links to its Customer at conversion (Decision 4).
- Check automatically: no send before the button; the token works once for its person, expires, and gives access to no other person's data; the offer page prefills from the Address.
- Check by hand: draw a zone over a test address, tap Send, open the resume link on a phone and reach the price.

### Phase 5: quote page switcher and staff manual quote

- Build: Phase 0 verifies the facts above. Then the two custom fields; **Plan options** button on the Quotation; the quote page pills and Weekly or Biweekly switch; accept stores the choice and the Subscription follows it.
- Check automatically: accepting Premium Biweekly on a quote made for Standard Weekly creates a Premium Biweekly Subscription; a hand-built quote and an offer-made quote have the same lines for the same property; one line per group survives accept.
- Check by hand: build a quote by hand for a test customer, open the link, switch twice, accept, see the Subscription.

### Phase 6: self-service pause, change plan and cancel

- Build: three guided flows in the portal, each ending in a confirmation in every allowed channel with the security line. Cancel shows the pause alternative and asks the reason, stored on the Subscription as a Comment. Visits already planned follow spec 056 (never deleted).
- Check automatically: each flow checks ownership and the notice period; the last bill date shown equals the Subscription's; the confirmation is a Communication.
- Check by hand: pause then resume, change plan, and cancel a test subscription from an iPhone Safari at 414 px.

### Phase 7: "what happens next" on Home, and the enquiry-received message

- Build: a timeline on Home (enquiry, quote, sign-up, first visit, first invoice); the enquiry confirmation for the contact form and the offer page.
- Check automatically: each state shows the right step; the enquiry email is sent once per request.
- Check by hand: walk the whole journey on `evergro.local` and watch the marker move.

### Phase 8: the remaining WhatsApp events and templates

- Build: wire every event in Decision 9 through the one sender; submit the new templates with the owner; fall back to email only when WhatsApp is off for that customer (never both when one is enough for the event).
- Check automatically: one test per event kind that the right template is chosen and the switch is honoured; quiet hours stop non-urgent messages.
- Check by hand: trigger each event on the test account.

### Phase 9: enable the quote follow-ups

- Build: set `enabled: 1` on Quote Follow-up Day 1, 3 and 7 in `portal/fixtures/notification.json`, and send the WhatsApp `quote_sent` in step with day 1.
- Check automatically: a test quote gets day 1 once; an accepted quote gets none.
- Check by hand: confirm one real quote on production is read before enabling there (owner approves; see rule about production email).

## Tests

Backend tests in `portal/tests/` on `IntegrationTestCase`, per the global v16 rules. Playwright for the flows: the welcome after sign-up, the resume link, the quote switch and accept, and each self-service flow. Ruff after Python changes. No test sends a real WhatsApp or email: the sender is patched, and test sites keep emails muted.

## Out of scope

- One-off projects and project quotes.
- Registering the Meta business number (the owner does it in parallel).
- Dropping CRM (see the later decision).
- Moving customers to a new language or translating beyond English.
- A change to the referral discount rules (see Open questions).
- Production deploys. The owner asks for them.

## Later decision: drop CRM

Kept for later, not decided. Frappe CRM `CRM Lead` is used in `portal/services/lead_customer.py`, `offer_property.py`, `referral_signup.py`, `offer_sign_up.py`, `offer_quote.py`, `waitlist.py`, `naming.py`, `property_quotation.py`, `contact_form.py` and in `freepbx` `mirror.py`. About 404 leads exist on production. A replacement would be ERPNext's own `Lead` with a `Waitlist` status, which also lets a quote go to a Lead through ERPNext's own `_make_customer`. The work is a data migration of leads and notes, a rewrite of those modules, and a change to the freepbx mirror. Do any rewrite on v15 and merge to both branches. Decide after Phase 4 shows how much of the friction the lead fix removes.

## Open questions

1. **Referral scope.** Should the 10% per active friend, stacking to 100% on standard visit lines only, apply to more (add-ons, GreenCare)? The owner wants to check.
2. **Waitlist demand threshold.** What number of neighbours opens an area? Phase 3 needs a default for `waitlist_demand_threshold`.
3. **Rain-delay rule.** Who decides a rain delay, and what do we say if a visit moves more than one day?
4. **Cancel notice period.** Is it "before the next bill" (assumed) or a number of days? Fixes `cancel_notice_days` and the terms text.
5. **Quiet hours for WhatsApp.** What times, and does "on our way" ignore them (assumed yes)?
6. **Language and tone.** English only, South African spelling, first names only? Any Afrikaans or Zulu messages later?
7. **Payer versus occupant.** A child buying for a parent: do the messages go to the payer, the occupant or both, and who may pause or cancel? Needs a payer-and-occupant split on the Subscription or Customer, which this spec does not build. If the owner wants it, it becomes its own spec.
8. **Resume link lifetime.** How long does the area-opened link stay valid (assumed 30 days)?
9. **Follow-up days.** Keep days 1, 3 and 7 for the follow-ups, or the days 3, 7 and 14 that the order file lists?
10. **Meta template categories.** Which of the new templates Meta will accept as Utility is known only after submission.

## Progress

- 2026-12-17: spec written from the owner's decisions of the same day. Decision 9 of spec 035 (a Lead's quote makes the Customer at accept) was checked: no portal code does it; only ERPNext's `_make_customer` for an ERPNext Lead, which a CRM Lead is not. No code changed.
