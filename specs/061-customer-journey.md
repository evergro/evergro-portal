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

All dated 2026-12-17 and made by the owner unless marked **assumed**. Assumed ones are listed in Open questions. Decisions 15 to 24 record the owner's answers to round 1 of the open questions, also dated 2026-12-17. Decisions 25 to 29 record the owner's decisions after four independent reviewers (finance, customer, operations, market and legal) judged the 42-week idea, also dated 2026-12-17. Decisions 30 to 33 record the owner's later decisions of the same day on the visit guarantee, the pause fee, rain capacity and the announcement. Decisions 34 to 41 record the owner's build brief of the same day (deposit, PDFs, Notifications, tone, security line, WhatsApp, settings tabs, dashboards). Where a later row changes an earlier row, the later row wins.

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
| 12 | "What happens next" on Home | A timeline on the portal Home: enquiry, quote, sign-up, first visit, first invoice, with the current step marked. An enquiry-received confirmation goes out at once for the contact form and the offer page (Decision 23) |
| 13 | Quote follow-ups on | Enable the quote follow-up Notifications in the fixture after the owner reads the rendered text on dev (Phase 9, Decision 24). They do not change the account, so they carry no security line |
| 14 | Messages are Communications where they are about a record | Waitlist, area opened and welcome are recorded on the Customer, Lead or Address so staff can see what the customer was told. WhatsApp sends are recorded in the `WhatsApp Message` doctype of `frappe_whatsapp` and are not copied again |
| 15 | Waitlist opening threshold (owner, round 1 Q1) | Count waitlisted leads that gave consent, per suburb. An area is ready to open at 8 households within one suburb or within 2 km of each other. The number and the radius are settings in Evergro Portal Settings, not hard-coded. The waitlist email and the offer screen show "X of 8 neighbours" |
| 16 | Referral reward (owner, round 1 Q2) | Keep the existing rule: 10% off the referrer's standard visit lines for every friend who is active and paid up, capped at 100%. Say it plainly in the waitlist email: "10% off your lawn visits for every friend who joins". Add-ons and GreenCare stay outside it |
| 17 | Cancel and pause (owner, round 1 Q3) | The customer can cancel any time. The last bill is the current paid month, visits are kept until that month ends, and there is no partial refund. The notice is a setting. This replaces the "before the next bill" assumption. The pause part of this row is replaced by Decision 27 |
| 18 | Rain delay (owner, round 1 Q4) | Staff mark a day as rained off. Every affected customer then gets the new date automatically in the app, by email and by WhatsApp. **The "no credit and no change in the charge" part is replaced by Decision 30**: the visit is always rescheduled within the same week, and a credit is only the safety net when we truly fail |
| 19 | WhatsApp hours (owner, round 1 Q5) | WhatsApp sends only from 07:00 to 19:00 South Africa time, set in settings. A message triggered outside those hours waits until 07:00. Security messages (password change, card change) go straight away. Marketing messages such as referral nudges need an explicit tick at sign-up (POPIA) |
| 20 | Payer versus occupant (owner, round 1 Q6) | Not built in this spec. The plan gets one optional contact, "Also tell this person about visits" (name and phone), who receives the visit messages. A full payer and occupant split is a later spec |
| 21 | Language (owner, round 1 Q7) | English only. Wording is simple and every string goes through `_()` |
| 22 | Quote page default plan (owner, round 1 Q8) | The quote page recommends Standard by default. The recommended package is a field on the quote template, and staff can override it per quote. The page opens on the recommended plan and on the Weekly or Biweekly choice saved from the offer |
| 23 | Enquiries have no staff reply step (owner, round 1 Q9) | A guest is either inside a Route Zone and gets the offer page, or outside and gets the waitlist email. The confirmation goes out immediately. There is no "reply within one working day" promise and no staff overdue alert. WhatsApp enquiries, where a person messages us first, are planned in a later spec |
| 24 | Quote follow-ups (owner, round 1 Q10) | Enable them only after the owner reads the rendered text on dev. WhatsApp goes on day 3 only. Follow-ups stop when the quote is accepted or declined. The days of the email follow-ups are still open (Open question 3) |
| 25 | Winter closure (owner, after the four-reviewer check) | The company closes about 4 weeks in August. The dates are settings: a `Service Closure` child table in Evergro Portal Settings with a from date and a to date per row. Customers pay 12 equal monthly payments, the price stays the same, and they get about 43 visits a year. Service stays month to month with no fixed term, because a fixed term brings Consumer Protection Act section 14 risk. The visit generator skips closure weeks. Visits that already exist in the closure are marked Skipped, never deleted (spec 056). Rain makeups never run into the closure: a late-July rain delay moves to the first open September day, or is dropped |
| 26 | Wording and where visits show (owner) | Call it a "winter rest", never "42-week". About 43 visits is shown only on the plan page and the quote. Everywhere else the customer sees actual dates. The portal Schedule calendar shows a grey "Winter rest" band, and Home shows a "visits delivered this year" line. A heads-up email and WhatsApp go out 2 weeks before the closure, and a welcome-back message in the last week of August. The quote, the welcome email and the terms and conditions state the closure dates. The invoice shows the visit count. Customers do not see a per-visit price (decision of 2026-11-29). Sample wording from the customer reviewer: "Your lawn gets a winter rest. We visit about 43 times a year and take a short break in August, when grass barely grows. You pay the same each month, all year." |
| 27 | Limited pause (owner, replaces the pause part of Decision 17) | The customer can pause for 1 to 3 months, at most once a year, and not inside the closure. A flat fee applies for each month paused (Decision 31). The customer gets a reminder 7 days before the resume date and confirms the resume date. A setting caps how many customers may pause in the same month (suggested 25%). While paused, the visit generator skips and billing stops except the pause fee (Decision 31). The length limits, the reminder days, the yearly limit and the cap are settings |
| 28 | Crew in August (owner) | The crew has paid leave and does billable winter work (overseeding, irrigation, tree work). The owner must confirm pay and labour-law details (open question 10). This spec builds nothing for crew pay |
| 29 | Catch-up after the closure (owner) | No surcharge. The first two September rounds get a longer time budget per stop (the time budget of spec 006), so the crew can cut the longer grass. The extra time is a setting |
| 30 | Visit guarantee, then credit (owner, 2026-12-17, replaces Decision 18's "no credit") | Applies because the 42-week winter-rest model was chosen: the customer pays for every week outside the closure, so every paid week gets a visit. Rain, a public holiday or any other delay: the visit is always rescheduled **within the same week**, even on a public holiday or a Saturday. Only if we truly fail to visit in that week does the customer get that visit credited off the next invoice. A credit is the safety net, not the plan. A credit is the monthly price divided by the visits in that month, rounded; the rule and the rounding live in settings (`visit_credit_rounding`). The exact calculation is open question 13. The rain message gives the new date within the same week |
| 31 | Pause fee (owner, 2026-12-17, settles open questions 5 and 6) | A flat R100 for each month paused, in the setting `pause_fee_per_month`. It is charged by the card on file on the normal billing day while the subscription is paused. The fee is a standard Item on the invoice, not a custom field |
| 32 | Rain capacity (owner, 2026-12-17) | Each Route Zone keeps a catch-up day in the week, Friday or Saturday, where rained-off visits move. If a whole week is rained off, the next week gets extra crew hours so the backlog clears. The catch-up day is a field on the Route Zone. Pay and holiday work for Saturdays and public holidays is open question 14 |
| 33 | Announcement to the 15 live customers (owner, 2026-12-17) | Decided later. Open question 6 lists the options |
| 34 | Quote deposit rule (owner, 2026-12-17) | A once-off quote with a total above `quote_deposit_threshold` (default R5000) takes `quote_deposit_percent` (50%) to accept. A total at or under the threshold is paid in full to accept. Monthly service quotes (packages that make a Subscription) take no deposit, as before. The Terms and Conditions page and the default quotation terms read both settings |
| 35 | Fewer PDFs (owner, 2026-12-17) | The email body shows the key facts and one button. The button is a general link that works without a login: the quote key link, the Paystack pay link for an invoice, a receipt link. Anything without a general link asks the customer to log in, then returns them to the place. A PDF is attached only to an invoice, a receipt and a sent or accepted quote. Never on reminders, visit messages, notices, welcome or waitlist |
| 36 | Emails are Notifications (owner, 2026-12-17) | Emails use the Notification doctype wherever possible so staff edit them in the Notification list, and each sends a Communication (a small hook on the Notification sender if Frappe does not record one). Emails with a computed body stay Email Templates and are listed in the messages catalogue. New Notification rows ship `enabled = 0`. Names are plain English Title Case |
| 37 | One voice (owner, 2026-12-17) | One warm plain voice for every customer: short sentences, one action first, one button, no jargon, no emoji in email, at most one in WhatsApp, English only. Personas differ in channel and timing, not wording |
| 38 | Security line in two tiers (owner, 2026-12-17) | Sensitive changes (password, new device login, card, email or phone, cancel) get the long line with an action and a number: "Wasn't you? Reset your password now at {portal_url} and call us on {support_phone} so we can secure your account." Less sensitive changes (plan, frequency, billing day, address, zone, pause, resume) get "If this wasn't you, change your password or contact us straight away." Two Email Templates, `Security line sensitive` and `Security line standard`, included by one macro. Phone and portal URL come from the settings `support_phone` and `portal_url` |
| 39 | WhatsApp is built but off (owner, 2026-12-17) | A master switch `whatsapp_enabled` in Evergro Portal Settings, default off. The sender in `notify()` chooses a template by Notification Type, honours `is_message_allowed(customer, kind, "WhatsApp")`, and sends only from `whatsapp_send_from` to `whatsapp_send_until` (07:00 to 19:00, South Africa); security messages ignore the hours. With the switch off it records what would have been sent as a dry run. All templates are listed in `.claude/whatsapp-templates.md` |
| 40 | Settings use Tabs (owner, 2026-12-17) | Evergro Portal Settings, Paystack Gateway Setting, FreePBX Settings and AI Receptionist Settings use Tab Breaks. Fieldnames stay, so no data moves. Portal tabs: General, Payments, Referrals, Quotes and deposit, Pricing, Visits and schedule, Messages, Website, Push |
| 41 | Desk dashboards click through (owner, 2026-12-17) | Every Number Card and Dashboard Chart opens a filtered list or report of exactly the records counted. Document Type cards with filters replace Custom method cards where a filter can say it |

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

- **Enquiry received:** "Thanks {name}. We have your request for a lawn quote. We will message you as soon as we know whether we cut lawns in your area. Nothing to do now."
- **Waitlist:** "Hi {name}. We do not cut lawns in {suburb} yet, so you are on our waitlist. We open a new area when {threshold} neighbours join, and {count} of {threshold} have so far. Share your link and you get 10% off your lawn visits for every friend who joins, and their first cut is free: {link}"
- **Area opened:** "Good news {name}. We now cut lawns in {suburb}. Your details are saved, so you can see your price, add a card and start in two minutes: {resume link}"
- **Welcome:** "Welcome to Evergro, {name}. Your first visit is {date}. We will message you the day before and when we are on our way. You pay monthly in advance by card on the {billing day}, and you can pause or cancel in the portal any time. Your last bill is the month you have paid for, and we keep cutting until it ends. Log in here: {set-password link}. Share Evergro and save: {referral link}"

## Build order for this build (2026-12-17)

Lanes run one after another on branch `feat/061-customer-journey`. Each commits cleanly and leaves the tree clean.

| Lane | Work |
| :--- | :--- |
| 1 | Reconcile this spec. Quote deposit rule (Decision 34). Tab Breaks on the four settings forms, with the new settings fields for this spec in their tabs (Decision 40) |
| 2 | Messages catalogue; emails move into the Notification list with a recorded Communication; security block (Decision 38); PDF and general-link policy (Decision 35) |
| 3 | WhatsApp templates and the dry-run sender (Decision 39) |
| 4 | Desk dashboards (Decision 41) |
| 5 | The journey product phases below, in order of value |

The phases below keep their numbers. Phase 1 (shared block and welcome) belongs to lane 2, Phase 2 and the template work of Phase 8 to lane 3, and Phases 3 to 10 to lane 5.

## Data

New custom fields, to be added to `specs/data-model.md` in the phase that creates each:

| Where | Field | Phase | Why no standard field works |
| :--- | :--- | :--- | :--- |
| Quotation Item | `custom_choice_group` (Data) | 5 | Nothing standard groups lines as "pick one" (Decision 3) |
| Quotation Item | `custom_is_recommended` (Check) | 5 | Nothing standard marks the recommended option |
| Evergro Portal Settings | `waitlist_demand_threshold` (Int, default 8), `waitlist_demand_radius_km` (Float, default 2) | 3 | A setting, not a hard-coded number (Decisions 6 and 15) |
| Evergro Portal Settings | `whatsapp_send_from`, `whatsapp_send_until` (Time, default 07:00 and 19:00) | 8 | Decision 19 |
| Evergro Portal Settings | `pause_minimum_months`, `pause_maximum_months` (Int, default 1 and 3), `pause_reminder_days` (Int, default 7), `pause_maximum_per_year` (Int, default 1), `pause_maximum_share_percent` (Percent, suggested 25) | 6 | Decision 27 |
| Evergro Portal Settings | `pause_fee_per_month` (Currency, default 100) and the Item that carries it | 6 | Decision 31. A standard Item on the invoice, not a custom field |
| Evergro Portal Settings | `visit_credit_rounding` (Select, for example nearest rand) and the Item that carries the credit | 6 | Decision 30. Monthly price divided by visits in the month, rounded. Exact rule is open question 13 |
| Evergro Portal Settings | `catch_up_extra_crew_hours` (Float) | 10 | Decision 32. Extra crew hours given to the week after a fully rained-off week |
| Route Zone | `catch_up_weekday` (Select: Friday or Saturday, default Friday) | 10 | Decision 32. Each zone has its own catch-up day where rained-off visits move. Check first that Route Zone has no such field |
| Evergro Portal Settings | `service_closures` (Table of the child doctype `Service Closure`: `from_date`, `to_date`) | 10 | Decision 25. The dates are settings, not hard-coded. A child table because the dates change every year |
| Evergro Portal Settings | `closure_heads_up_days` (Int, default 14), `catch_up_extra_minutes_per_stop` (Int), `catch_up_round_count` (Int, default 2) | 10 | Decisions 26 and 29 |
| Quotation template (or the Evergro Portal Settings default) | `recommended_package` (Link to Item) | 5 | Decision 22. Check where the quote template lives before choosing the doctype |
| Subscription or Customer | `also_notify_name`, `also_notify_phone` (Data) | 6 | Decision 20. One optional extra contact, not a payer split |
| Lead or Address | `marketing_consent` (Check) | 3 | Decision 19, the explicit tick at sign-up |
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

- Build: on join, the waitlist email and WhatsApp; the threshold and radius settings and "X of 8 neighbours" counted per suburb or 2 km from consented waitlisted leads (Decision 15); the referral link and the plain "10% off your lawn visits for every friend who joins" line (Decision 16); the same count on the offer screen.
- Check automatically: join twice and get one message; the count text follows the settings; leads without consent are not counted; no message without consent.
- Check by hand: join the waitlist from a test address outside every zone and read both messages.

### Phase 4: area opens, staff batch, resume link; CRM lead fix

- Build: when a Route Zone covers waiting people, one ToDo for staff with the list and a **Send** button; Send emails and WhatsApps each person a resume link; `/offer/<campaign>?resume=<token>` prefills name, phone, email, pin and shapes from the Address and goes to the price. The CRM Lead carries address and email and links to its Customer at conversion (Decision 4).
- Check automatically: no send before the button; the token works once for its person, expires, and gives access to no other person's data; the offer page prefills from the Address.
- Check by hand: draw a zone over a test address, tap Send, open the resume link on a phone and reach the price.

### Phase 5: quote page switcher and staff manual quote

- Build: Phase 0 verifies the facts above. Then the two custom fields and the recommended-package field on the quote template; **Plan options** button on the Quotation; the quote page pills and Weekly or Biweekly switch, opening on the recommended plan (Standard by default, staff can override per quote) and on the frequency saved from the offer (Decision 22); accept stores the choice and the Subscription follows it.
- Check automatically: accepting Premium Biweekly on a quote made for Standard Weekly creates a Premium Biweekly Subscription; a hand-built quote and an offer-made quote have the same lines for the same property; one line per group survives accept.
- Check by hand: build a quote by hand for a test customer, open the link, switch twice, accept, see the Subscription.

### Phase 6: self-service pause, change plan and cancel

- Build: three guided flows in the portal, each ending in a confirmation in every allowed channel with the security line. Cancel works any time, shows the pause alternative, asks the reason (stored on the Subscription as a Comment), and ends service at the end of the paid month with no partial refund. Pause follows Decision 27: 1 to 3 months, at most once a year, not inside the closure, a flat fee of `pause_fee_per_month` for each month paused, charged by the card on file on the normal billing day (Decision 31), a reminder 7 days before resume that asks the customer to confirm the resume date, and a cap on how many customers may pause in the same month. While paused the visit generator skips and billing stops except the pause fee. A visit credit under Decision 30 is a negative line on the next invoice. Plan Change and Pause screens offer the optional "also tell this person about visits" contact (Decision 20). Visits already planned follow spec 056 (never deleted).
- Check automatically: each flow checks ownership and the pause limits from settings (length, once a year, outside the closure, monthly cap); the last bill date shown equals the Subscription's; the confirmation is a Communication; the resume reminder is queued 7 days ahead; a paused month adds one fee line of the setting's amount and no visit lines; a credit is monthly price divided by visits in the month, rounded by the setting.
- Check by hand: pause then resume, change plan, and cancel a test subscription from an iPhone Safari at 414 px.

### Phase 7: "what happens next" on Home, and the enquiry-received message

- Build: a timeline on Home (enquiry, quote, sign-up, first visit, first invoice); the enquiry confirmation for the contact form and the offer page, sent immediately and with no reply promise or staff alert (Decision 23).
- Check automatically: each state shows the right step; the enquiry email is sent once per request.
- Check by hand: walk the whole journey on `evergro.local` and watch the marker move.

### Phase 8: the remaining WhatsApp events and templates

- Build: wire every event in Decision 9 through the one sender; the rain delay is sent to every affected customer when staff mark a day rained off, with the new date inside the same week (Decision 30), and a different message if we truly failed the week and a credit follows; submit the new templates with the owner; fall back to email only when WhatsApp is off for that customer (never both when one is enough for the event).
- Check automatically: one test per event kind that the right template is chosen and the switch is honoured; outside 07:00 to 19:00 a message waits until 07:00, except security messages; marketing messages need the sign-up tick.
- Check by hand: trigger each event on the test account.

### Phase 9: enable the quote follow-ups

- Build: after the owner reads the rendered text on dev, set `enabled: 1` on the quote follow-up Notifications in `portal/fixtures/notification.json` (days to settle, Open question 3), add the WhatsApp on day 3 only, and stop all follow-ups when the quote is accepted or declined.
- Check automatically: a test quote gets each follow-up once and the WhatsApp only on day 3; an accepted or declined quote gets none.
- Check by hand: confirm one real quote on production is read before enabling there (owner approves; see rule about production email).

### Phase 10: winter closure

- Build: the `Service Closure` child table in Evergro Portal Settings (Decision 25); the visit generator skips closure weeks and a paused subscription; existing visits inside the closure are marked Skipped, never deleted; rain makeups never land in the closure (a late-July delay moves to the first open September day or is dropped); the grey "Winter rest" band on the Schedule calendar and the "visits delivered this year" line on Home; the heads-up email and WhatsApp 2 weeks before and the welcome-back message in the last week of August; the closure dates in the quote, the welcome email and the terms and conditions; the visit count on the invoice; the longer time budget per stop for the first two September rounds (Decision 29). The visit generator also reads the Route Zone catch-up day: rained-off visits move to it inside the same week, even on a Saturday or a public holiday, and a fully rained-off week adds `catch_up_extra_crew_hours` to the next week (Decisions 30 and 32). A visit missed in a paid week raises a credit line for the next invoice. The plan page and quote show "about 43 visits" and nothing else does (Decision 26). The Subscription Plan visit count and the biweekly count wait for open questions 5 and 7.
- Check automatically: no visit is generated inside a closure; existing visits in it become Skipped and none is deleted; a rain delay never lands in the closure and stays in the same week; a rained-off visit moves to the zone's catch-up day; a fully rained-off week adds crew hours to the next; a truly missed visit becomes a credit on the next invoice; the band, the Home line and the invoice visit count show; the heads-up goes out 14 days ahead and only once; the September time budget applies to the first two rounds only; no per-visit price reaches the customer.
- Check by hand: set a closure on `evergro.local`, open the Schedule on an iPhone Safari at 414 px and see the grey band, read the heads-up and welcome-back messages, and read the quote against the sample wording in Decision 26.

## Tests

Backend tests in `portal/tests/` on `IntegrationTestCase`, per the global v16 rules. Playwright for the flows: the welcome after sign-up, the resume link, the quote switch and accept, and each self-service flow. Ruff after Python changes. No test sends a real WhatsApp or email: the sender is patched, and test sites keep emails muted.

## Out of scope

- One-off projects and project quotes.
- Registering the Meta business number (the owner does it in parallel).
- Dropping CRM (see the later decision).
- Any language other than English (Decision 21).
- A change to the referral discount rules (Decision 16 keeps them).
- A full payer and occupant split (Decision 20), and WhatsApp enquiries from people who message first (Decision 23): both are later specs.
- A credit for a rain delay that is rescheduled within the same week (Decision 30). A credit exists only when we truly miss the week.
- Crew pay for Saturday and public holiday work (open question 14).
- Crew pay and labour-law terms for the August leave (Decision 28). The owner confirms them first.
- A winter care add-on (open question 8), until the owner decides.
- Showing a per-visit price to the customer (decision of 2026-11-29).
- Production deploys. The owner asks for them.

## Later decision: drop CRM

Kept for later, not decided. Frappe CRM `CRM Lead` is used in `portal/services/lead_customer.py`, `offer_property.py`, `referral_signup.py`, `offer_sign_up.py`, `offer_quote.py`, `waitlist.py`, `naming.py`, `property_quotation.py`, `contact_form.py` and in `freepbx` `mirror.py`. About 404 leads exist on production. A replacement would be ERPNext's own `Lead` with a `Waitlist` status, which also lets a quote go to a Lead through ERPNext's own `_make_customer`. The work is a data migration of leads and notes, a rewrite of those modules, and a change to the freepbx mirror. Do any rewrite on v15 and merge to both branches. Decide after Phase 4 shows how much of the friction the lead fix removes.

## Open questions

Round 1 of the owner's answers closed the questions on referral scope, the waitlist threshold, the rain delay, the cancel notice, WhatsApp hours, language and tone, and payer versus occupant (Decisions 15 to 21). The pause fee amount and mechanism are closed by Decision 31. Still open:

1. **Resume link lifetime.** How long does the area-opened link stay valid (assumed 30 days)?
2. **Meta template categories.** Which of the new templates Meta will accept as Utility is known only after submission.
3. **Follow-up days.** `portal/fixtures/notification.json` has the quote follow-ups on days 1, 3 and 7, but order.md item 13 (spec 020) says days 3, 7 and 14. Settle which days the emails use before Phase 9.
4. **Marketing consent wording.** What exact words does the sign-up tick use for referral nudges and the area-opened message (Decision 19)?
5. **Visit count on the Subscription Plan.** How does the plan carry about 43 visits a year when `custom_visits_per_month` is a number per month? The finance reviewer flagged it. Decide before Phase 10.
6. **Announcement to the 15 live customers.** Their price stays but their visits drop because of the closure, and the owner decides later how and when to tell them (Decision 33). Options: (a) email now plus a WhatsApp in July before the closure; (b) phone each customer first, then confirm by email; (c) put it with the next invoice. Settle the wording and the date before the heads-up goes out, and have the owner read it.
7. **Biweekly customers in the closure.** How many visits do biweekly customers get in the closure, and what do they see?
8. **Winter care add-on.** Do we offer an add-on for the closure weeks (for example overseeding or irrigation checks)?
9. **Legal check.** Have a lawyer check the terms and conditions, the month-to-month wording and the closure notice before launch.
10. **Crew leave and winter work.** Confirm pay, leave rules and labour-law terms for paid August leave with billable winter work (Decision 28).
11. **Competitor check.** Call 3 to 5 local competitors to see whether they close in August and how they price it.
12. **Debit with no visible service.** The reviewers' risk is that an August debit with no visit looks like charging for nothing. Mitigation is decided: the invoice and the portal show visits delivered (Decision 26). Check on dev that this reads clearly to a customer before launch.
13. **Exact credit calculation.** Decision 30 sets the rule as monthly price divided by visits in that month, rounded. Confirm the rounding (nearest rand or down), which visit count to use in a month with five weeks or a closure week, how a biweekly customer's credit works, and whether a credit is capped at the month's price.
14. **Holiday and Saturday work and crew pay.** Confirm with the owner how the crew is paid for Saturday and public holiday catch-up work, and whether the extra crew hours after a rained-off week (Decision 32) are paid overtime or covered by standby hours.

## Progress

- 2026-12-17: spec written from the owner's decisions of the same day. Decision 9 of spec 035 (a Lead's quote makes the Customer at accept) was checked: no portal code does it; only ERPNext's `_make_customer` for an ERPNext Lead, which a CRM Lead is not. No code changed.
- 2026-12-17: recorded the owner's answers to round 1 of the open questions as Decisions 15 to 24, updated the data, phases, wording and out of scope to match, and removed the closed questions. Removed the "reply within one working day" promise from the enquiry message. No code changed.
- 2026-12-17: recorded the owner's winter closure, limited pause and crew decisions as Decisions 25 to 29, after four independent reviewers (finance, customer, operations, market and legal) judged the 42-week idea. The pause rule of Decision 17 (1 to 3 months, reminder 7 days before) is replaced by Decision 27. Added the closure and pause settings to Data, Phase 10 (winter closure), changes to Phase 6, three Out of scope items and open questions 5 to 14. No code changed.
- 2026-12-17: recorded the owner's decisions on the visit guarantee, pause fee, rain capacity and announcement as Decisions 30 to 33. Decision 18's "no credit and no change in the charge" is replaced: every paid week outside the closure gets a visit, rain delays always move within the same week, and a credit is only the safety net. The pause fee is a flat R100 a month (`pause_fee_per_month`), which closes the old open questions 5 and 6. Added the Route Zone `catch_up_weekday` and the credit and crew-hours settings to Data, and updated Phases 6, 8 and 10, Out of scope and the open questions, which are renumbered 1 to 14. No code changed.
- 2026-12-17 (lane 4a, portal part of brief item 8): Evergro workspace dashboards done as standard Number Card and Dashboard Chart files in `portal/evergro/` (nine Document Type cards with `filters_json`, one Group By chart on Address by suburb), so a migrate overwrites existing ones. Changed from the plan: a suburb sits on the Address, so the chart cannot filter to Waitlist status (the Waitlist Leads card and the Waitlist by area report can); Portal Logins counts Users with the Customer role instead of Customers; accepted quotes use `modified` as the accept date. `portal/tests/test_evergro_dashboard.py` checks card count equals list count. Paystack and FreePBX dashboards are other lanes.

- 2026-12-17, lane 1: spec reconciled with Decisions 34 to 41 and the build order. Quote deposit rule built (setting `quote_deposit_threshold`, `quote_pricing.get_amount_due_to_accept`, quote page and sheet, terms page and default quotation terms read the settings, tests at exactly R5000, just above and for a monthly quote). Evergro Portal Settings now has Tab Breaks and the new fields of this spec (waitlist, pause, credit rounding, winter rest with the new `Service Closure` child table, catch-up, WhatsApp switch and quiet hours, support phone, portal URL). Change from the plan: the fields of Phases 3, 6, 8 and 10 were added now so the settings form is laid out once; the code that reads them comes with those phases. The existing production "Standard Quotation Terms" record is not rewritten (staff own it); the owner edits its once-off line by hand.
- 2026-12-17, lane 3 (brief item 6, WhatsApp): the sender is `portal/services/whatsapp.py`, called from `notify()` for every Notification Type that has a template and directly (`send_template`) for events without a kind (security, waitlist, area opened, rain delay). Order of checks: phone, the customer's WhatsApp switch (`is_message_allowed`; marketing templates use `promotions`, so they need the explicit tick; security skips the switches), the master switch (off writes a masked "WhatsApp dry run" Comment on the record), quiet hours 07:00 to 19:00 South Africa (outside them a "WhatsApp queued" Comment, sent by a 15-minute cron; security exempt), then a frappe_whatsapp `WhatsApp Message`. No new doctype: the dry run and the queue are Comments, because `WhatsApp Message` sends on insert and has no draft status. 25 journey templates are in `portal/config/whatsapp_templates.json`, listed in `.claude/whatsapp-templates.md` and `docs/guides/whatsapp-templates.md`. Changed from the plan: the approved `card_on_file_*` templates are not reused for payment received, failed and card expiring, because their variables start at {{2}}; new templates replace them. Buttons are static only (frappe_whatsapp cannot fill a dynamic button from a Customer), so links go in the body. Marketing consent on a Lead (`marketing_consent`, Phase 3) is not built: the caller of a lead message must check it. `notify()` takes `whatsapp_values` for the variables beyond the customer's first name and the link. Tests: `portal/tests/test_whatsapp.py`. The templates still need creating as WhatsApp Templates records and Meta approval, and the switch stays off until then.
- 2026-12-17, lane 2 (brief items 2 to 5 and the catalogue of item 10): the shared security line is two Email Templates (**Security Line Sensitive**, **Security Line Standard**) read through the Jinja method `get_security_line(tier)`, with `get_button`, `get_portal_link`, `get_support_phone` and `get_neighbour_progress` beside it (`portal/services/message_blocks.py`); phone and portal address come from settings, the phone falling back to the default Company's. 14 new customer emails are Notifications shipped off (the kinds of `notify()` through a Notification on the Notification Log, plus Enquiry Received, Waitlist Joined, Quote Sent, Quote Accepted and Password Changed), and the three quote follow-ups and Pre-pay Discount Lapsed were rewritten in the one voice with one button and no PDF. Frappe v15 `Notification.send_an_email` already makes a Communication, so no sender hook was needed; two small hooks (`message_email.py`) set the recipient from the customer's email switch and point the Communication at the Customer. One custom field was added, `Notification Log-custom_email_to` (listed in the data model), because a Notification condition sees only `doc`. Methods `portal_quote_accepted` and `portal_password_changed` fire the two Notifications that no document event covers, and `set_waitlist_status` now saves the lead as a document so the waitlist email sees the change. A migrate used to switch every Notification back to the fixture's value; `remember_message_switches` and `restore_message_switches` keep the switches staff set. Could not be a Notification: Welcome and Area Opened (one-time or batch links, so Email Templates; `welcome_email.send_welcome` is built and tested but not wired to an event), Portal Invite, the Campaign Offer, the old Visit day change email (steps aside once its Notification is on), and every `frappe_paystack` email (computed bodies; see the catalogue). Not built: login from a new device and password-reset confirmation (Frappe v15 has no hook), cancel confirmed and self-service pause (the flows do not exist), a referral link for a waitlisted lead (a lead has no code). In `frappe_paystack` (branch `feat/061-paystack-emails`): the refund receipt is now a recorded Communication, reminders and the overdue card notice lost their PDF (and the PDF note), emoji left the templates and the receipt subject, and the receipt Notification keeps its PDF. The login redirect already keeps the target (`test_indexing.py`). The catalogue is `docs/guides/messages-catalogue.md`.
- 2026-12-17, lane 5a (brief item 9, first half): built Phases 1, 3, 4 and 7 as four slices. (1) The welcome is sent once by `welcome_email.send_welcome_to_customer` when a customer with a plan has a saved card and a submitted payment, whichever came last (hooks on Paystack Customer Authorization and Payment Entry); the `welcome` WhatsApp is sent from there and no longer from Plan Started. (2) Enquiry Received and Waitlist Joined are Notifications on the Method event (`lead_messages`), called after the property is saved so the "X of N" count includes the lead, once per join; the WhatsApp sender now also sends to a CRM Lead's phone (`lead=`). Changed from the plan: a lead cannot have a referral code (Customer Referral needs a customer), so the waitlist message links the running referral offer and promises only the friend's free first cut, not the referrer's 10%; the owner decides whether to give leads a code. No `marketing_consent` field was added: every offer request is refused without the consent tick, so all leads reaching these messages consented. (3) Area open: Route Zone button **Send area-open messages** with a preview and Approve (`portal.api.staff`), `area_open.approve` sends to the previewed leads only, once for each zone, closes the zone's ToDo. The resume link is `/offer/standard?resume=<token>`: a SHA-256 hash in a Comment on the lead, valid `resume_link_days` (30, new setting), refused when expired, wrong, tampered or after sign-up, and removed from the stored email. The offer flow opens at the plan; the drawn answers to the offer questions are not restored (they are in the lead's note only). Queued WhatsApp entries are emptied after handling because they can hold the link. (4) Home timeline from `journey_timeline.get_timeline`, shown until the first invoice is paid. Phase 9 days: kept 1, 3 and 7, all disabled (Open question 3 closed for now). Tests: `test_journey_messages`, `test_area_open`, `test_journey_timeline`, vitest `resume`, `JourneyTimelineCard`, Playwright `offer-resume`. The portal has no dark mode, so screenshots are light only. Not done: Phases 5, 6, 8 (remaining events) and 10, and the Phase 9 enabling and day-3 WhatsApp.
