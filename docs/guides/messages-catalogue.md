---
title: Every message we send a customer
---
This page lists every email, Notification, in-app message and WhatsApp template the customer journey sends: what starts it, which channel carries it, whether it has a PDF, whether its button works without a login, how strong its security line is and whether it ships on. Staff read it to find the right place to edit a message. It follows spec 061 (Decisions 34 to 41).

## 1. How the messages are built

| Part | Where it lives | Notes |
| :--- | :--- | :--- |
| In-app message and push | `notify()` in `portal/services/customer_notifications.py` | Writes one **Notification Log** per login. Always on. The bell reads it |
| Email that is a **Notification** | Desk > **Notification** list | Staff edit the subject, words and button here. Every new one ships off (`enabled = 0`) |
| Email that is an **Email Template** | Desk > **Email Template** list | Used where the body is computed or holds a one-time link, so a Notification cannot send it |
| Security line | Email Templates **Security Line Sensitive** and **Security Line Standard** | One place to edit. A message adds it with `{{ get_security_line("sensitive") }}` or `{{ get_security_line("standard") }}` |
| Button | `get_button(label, url)` | One button in every message, one green, so the colour is in one place |
| Phone and portal address in the security line | **Evergro Portal Settings** > **Messages** > `support_phone`, `portal_url` | When `support_phone` is empty the line uses the default Company's phone |
| WhatsApp | `portal/services/whatsapp.py`, templates in `portal/config/whatsapp_templates.json` | Built, switched off by `whatsapp_enabled`. See [WhatsApp templates](whatsapp-templates.md) |

### How a Notification sends an email and records it

Frappe v15 `Notification.send_an_email` already makes a **Communication** before it queues the mail (`communication_type = Automated Message`), so no hook on the sender is needed. Our Notifications on a **Notification Log** (the `notify()` kinds) need two small hooks, both in `portal/services/message_email.py`:

1. `Notification Log` `before_insert` fills the custom field `custom_email_to` with the login's address, but only when the customer takes this kind by email (the customer's **Emails** switches, `is_message_allowed`). The Notification's recipient is that field, so a customer who switched the kind off gets the bell and no email. A card change ignores the switch, because it is how a customer finds out it was not them.
2. `Communication` `before_insert` points the Communication at the **Customer**, so staff see what the customer was told on the customer's timeline.

A migrate imports the fixture over the site's Notifications. `remember_message_switches` and `restore_message_switches` (before and after the migrate) keep each Notification's on or off switch, so editing the words in the app never switches a message off. Editing the words in Desk is overwritten by the next migrate: change the fixture too.

### PDF and link rules

- A PDF is attached only to the invoice, the receipt, the sent quote and the accepted quote. A reminder, a notice, the welcome, the waitlist message and every visit message carry none.
- The button is a general link that works without a login where one exists: the quote key link (`/quote/<name>?key=`), the Paystack pay link, the receipt link. Where none exists the button is a portal link. A guest who opens `/portal/...` is sent to `/login?redirect-to=<that path>` and back to the page after logging in (`portal/www/portal/index.py`, tested in `test_indexing.py`).

## 2. Emails that are Notifications (portal)

All ship off. **Security** is the tier of the line at the foot: **long** is the sensitive line with an action and a number, **short** is the standard line, **none** has no line because nothing about the account changed.

| Notification | Trigger | Channel | PDF | General link | Security | Default |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Enquiry Received | The contact form, or a quote request from an offer page that is not waitlisted (`portal_enquiry_received`, called by `lead_messages.send_enquiry_received`). Also a WhatsApp, `enquiry_received` | Email | No | Yes, the services page | none | Off |
| Waitlist Joined | An offer request from a pin outside every zone makes the lead join the waitlist, once, after its property is saved (`portal_waitlist_joined`). Also a WhatsApp, `waitlist_joined`. Says "X of N neighbours" from the setting | Email | No | Yes, the running referral offer (a lead has no referral code of its own: the Customer Referral needs a customer) | none | Off |
| Quote Sent | A Quotation is submitted with a contact email | Email | Yes | Yes, the quote key link | none | Off |
| Quote Accepted | The customer accepts on the quote page (`portal_quote_accepted`) | Email | Yes | Yes, the quote key link | none | Off |
| Quote Follow-up Day 1, Day 3, Day 7 | Days after an Open quote (spec 020) | Email | No | Yes, the quote key link | none | Off |
| Pre-pay Discount Lapsed | An unpaid Pre-pay order loses its discount (spec 050) | Email | No | Yes, the quote key link | none | **On** (it was on before spec 061) |
| Plan Changed | Notification Log of kind Plan Changed | Email | No | No, portal link | short | Off |
| Billing Day Changed | Notification Log of kind Billing Day Changed | Email | No | No, portal link | short | Off |
| Visit Day Changed | Notification Log of kind Visit Day Changed (a property moved to a zone with another weekday). When on, it replaces the older Email Template **Visit day change** | Email | No | No, portal link | short | Off |
| Card Saved | Notification Log of kind Card Saved (a card is saved or changed) | Email | No | No, portal link | **long** | Off |
| Card Expiring | Notification Log of kind Card Expiring | Email | No | No, portal link | none | Off |
| Payment Failed | Notification Log of kind Payment Failed | Email | No | No, portal checkout (asks to log in, then returns) | none | Off |
| Service Paused | Notification Log of kind Service Paused (overdue invoice) | Email | No | No, portal checkout | none | Off |
| Referral Reward Earned | Notification Log of kind Referral Reward | Email | No | No, portal link | none | Off |
| Friend Started Paying | Notification Log of kind Referral Active | Email | No | No, portal link | none | Off |
| Password Changed | `login_security.update_password`, which wraps Frappe's own `update_password` (override_whitelisted_methods), so a reset by email link and a change in the portal both send it, once. Failure is logged and never blocks the change | Email, WhatsApp `security_password_changed` | No | Yes, the portal address | **long** | Off |
| New Login | The `on_login` hook (`login_security.check_new_device`) when a customer logs in from a device not seen before, by password or by login link. Never the first login, never staff | Email, WhatsApp `security_new_device` | No | Yes, the login page | **long** | Off |
| Visit Moved | Staff move a visit with a reason (the **Reschedule** button on a Service Visit), or accept a customer's request. Says the new date and the reason | Email, WhatsApp `visit_moved` | No | No, portal link | none | Off |
| Visit Done | Notification Log of kind Visit Done. Ends with the Google review button, see section 7 | Email, WhatsApp `visit_done` or `visit_done_review` | No | No, portal link | none | Off |

## 3. Emails that stay Email Templates

| Email Template | Trigger | Channel | PDF | General link | Security | Default | Why it is not a Notification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Portal Invite | Staff **Invite** in Desk (`portal/services/rollout.py`) | Email | No | Yes, the set-password link | none | On (staff action) | Its body holds a one-time set-password link that is removed from the stored Communication |
| Welcome | `welcome_email.send_welcome_to_customer`, once, when a customer with a plan has a saved card and a submitted payment, whichever came last (hooks on Paystack Customer Authorization after insert and Payment Entry on submit). Also a WhatsApp, `welcome` | Email | No | Yes, the set-password link | short | Sent once | The same one-time link, redacted the same way |
| Area Opened | Staff open a Route Zone, press **Send area-open messages**, read the preview and approve (`area_open.approve`). One email and WhatsApp (`area_opened`) for each waitlisted lead inside the zone, once for each zone | Email | No | Yes, the resume link `/offer/<campaign>?resume=<token>` (no login, hashed, 30 days) | none | Sent only on approval | A staff-approved batch. The stored copy and the queued mail have the token taken out |
| Evergro Campaign Offer | A staff member copies it into an email to leads | Email | No | Yes, the offer link | none | Staff action | Staff send it by hand to a list |
| Visit day change | Old zone-change email (`zone_change.send_notice`) | Email | No | No | none | On until the Notification **Visit Day Changed** is switched on | Kept so nothing stops; it steps aside once the Notification is on |
| Security Line Sensitive, Security Line Standard | Included by the Notifications above | Part of an email | No | | | | They are blocks, not messages |

## 4. Emails from `frappe_paystack`

`frappe_paystack` works without the portal, so it has its own emails and does not call the portal's blocks. They stay code-sent Email bodies (Jinja files in `frappe_paystack/templates/emails/`), because each is built by a scheduler job or a submit hook from amounts, kinds and dates that a Notification condition cannot read. Every one is a Communication on its document through `send_recorded_email`, including the refund receipt, which was a plain `frappe.sendmail` before spec 061.

| Email | Trigger | Channel | PDF | General link | Security | Default |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Invoice with pay link (Payment Request message) | A Sales Invoice or Order is submitted | Email | Yes | Yes, the Paystack pay link | none | On, as before |
| Plain invoice (Commercial customers, by EFT) | A Sales Invoice is submitted | Email | Yes | No | none | On, as before |
| Card notice ("your card will be charged") | A Sales Invoice is submitted for a customer with a saved card | Email | Yes | No pay link: the card is charged | none | On, as before |
| Payment reminders, levels 1 to 3 | The overdue job (days set in Paystack Gateway Setting) | Email | **No** (was yes) | Yes, the Paystack pay link | none | Off by default, as before |
| Overdue card notice | The overdue collection job, the day before it charges | Email | **No** (was yes) | No | none | On, as before |
| Payment received (the Notification **Payment Received - Thank You**) | A Payment Entry is submitted | Email | Yes (new sites) | No | none | Off |
| Refund receipt | A Paystack Refund Log is Completed | Email | Yes | No | none | On, as before |
| POS payment link | Staff send it from a POS Invoice | Email | No | Yes, the Paystack checkout link | none | Staff action |

The emoji in these templates and in the receipt subject are removed (spec 061 Decision 37). A site's own Payment Request message or receipt that staff edited keeps its words.

## 5. Emails that are Frappe's own

| Email | Where it is made | Notes |
| :--- | :--- | :--- |
| Reset your password | Frappe's `frappe/templates/emails/password_reset.html` | Not a Notification. The set-password link is the point of the email |
| Login from a new device | **New Login** (above) | Built on the `on_login` hook. The device is a hash of the device and browser family, kept as an Info Comment on the User |
| Password changed | **Password Changed** (above) | Built by wrapping `frappe.core.doctype.user.user.update_password`, so it covers the reset by email link too |
| Login link | Frappe's `login_with_email_link` template, from `portal.services.login_link.send_login_link` | System Settings: link on, 15 minutes. Frappe's words, not a Notification |

## 6. In-app messages (Notification Log kinds)

Every kind writes a Notification Log and a push (when the customer allows it). The WhatsApp template column is the name in `portal/config/whatsapp_templates.json`, sent only when `whatsapp_enabled` is on and the customer's WhatsApp switch allows it. Setting is the customer's switch the kind obeys.

| Kind | Setting | Email Notification | WhatsApp template |
| :--- | :--- | :--- | :--- |
| Visit Tomorrow | reminders | None | visit_tomorrow |
| Visit Done | completed | None | visit_done |
| Visit Moved | reminders | None | visit_moved |
| Visit Scheduled | reminders | None | None |
| Visit Skipped | reminders | None | None |
| Visit Change Requested | reminders | None | None |
| Visit Day Changed | reminders | Visit Day Changed | None |
| Invoice Issued | invoices | The invoice email of `frappe_paystack` | payment_link |
| Payment Received | invoices | The receipt of `frappe_paystack` | payment_received |
| Invoice Overdue | invoices | The reminders of `frappe_paystack` | None |
| Payment Failed | invoices | Payment Failed | payment_failed |
| Card Saved | invoices (always sent by email) | Card Saved | None |
| Card Expiring | invoices | Card Expiring | card_expiring |
| Quote Sent | invoices | Quote Sent (sent from the Quotation) | quote_sent |
| Pre-pay Lapsed | invoices | Pre-pay Discount Lapsed | None |
| Plan Started | invoices | None. The welcome covers it | welcome |
| Plan Changed | invoices | Plan Changed | plan_changed |
| Billing Day Changed | invoices | Billing Day Changed | None |
| Service Paused | invoices | Service Paused | None |
| Member Offer | promotions | None | None |
| Referral Added | referrals | None | None |
| Referral Active | referrals | Friend Started Paying | None |
| Referral Reward | referrals | Referral Reward Earned | None |

## 7. Messages with no trigger yet

| Message | What is missing |
| :--- | :--- |
| Visit on our way and quote accepted on WhatsApp | Templates exist for WhatsApp; the event that calls them is not built |
| WhatsApp for Visit Skipped, Visit Day Changed, Service Paused (overdue) and Referral Reward | Their templates (`visit_skipped`, `referral_reward`) say something else (staff skipped a visit, a named friend joined), so the in-app and email message goes alone until a template that fits is written |
| A waitlisted lead's own referral link and the 10% for them | A lead has no referral code, only a customer does, and a Customer Referral needs a customer as referrer. The waitlist message links the running referral offer and promises only the friend's free first cut. Decision for the owner: give leads a code and credit it when the lead becomes a customer |

## 8. Related pages

- [Choose which messages you get](choose-your-notifications.md)
- [See your notifications](see-your-notifications.md)
- [Invite customers to the portal](invite-customers-to-the-portal.md)
- [WhatsApp templates](whatsapp-templates.md)

## 7. The Google review ask

One button, **Rate us on Google**, to the Company's `custom_google_review_url` (spec 039). `review_ask.get_review_link` decides, in this order: the link and **Days between review asks** (`review_ask_days`, Evergro Portal Settings > Messages, 90, 0 switches it off) are set; the customer allows promotions on that channel; no invoice is overdue, no payment failed since the last good one, and (for a receipt) the payment was not late; the customer was not asked in the last `review_ask_days` days. The ask is written as an Info Comment on the Customer, one per event, so the email and the WhatsApp of one visit share it.

| Message | How the button gets in |
| :--- | :--- |
| Visit Done email | `{{ get_review_ask(doc.for_user, doc.document_type, doc.document_name) }}` in the Notification |
| Visit Done WhatsApp | Template `visit_done_review` replaces `visit_done` when the ask is allowed |
| Receipt email (frappe_paystack **Payment Received - Thank You**) | Not edited from this repo. A later paystack change adds `{{ get_review_ask(doc.party, "Payment Entry", doc.name, doc.name) }}` below its button. The Jinja method already exists and returns nothing when the ask is not allowed |

## 8. Pause, cancel, rain and credit (spec 061 Phase 6)

All five are Notifications on the Notification Log, shipped off, with a WhatsApp template in `portal/config/whatsapp_templates.json`.

| Message | Trigger | Channels | PDF | Security tier |
| :--- | :--- | :--- | :--- | :--- |
| Plan Paused | The customer confirms a pause | In-app, email, WhatsApp `service_paused` | No | Standard |
| Plan Resumed | The customer cancels a pause that has not started, or restarts a running pause early | In-app, email, WhatsApp `plan_resumed` | No | Standard |
| Plan Resume Reminder | Daily job, `pause_reminder_days` before the restart | In-app, email, WhatsApp `plan_resume_reminder` | No | None |
| Plan Changed | The customer confirms a change (the daily job that applies it sends nothing) | In-app, email, WhatsApp `plan_changed` | No | Standard |
| Plan Cancelled | The customer cancels | In-app, email (sent whatever the switches say), WhatsApp `service_cancelled` | No | Sensitive |
| Visit Credit | Daily job finds a missed paid week | In-app, email, WhatsApp `visit_credit` | No | None |

## 9. The winter rest messages (spec 061 Decision 26)

Both are Notifications on the Notification Log, shipped off, with a WhatsApp template in `portal/config/whatsapp_templates.json`. The daily job `closure_messages.send_closure_messages` sends them to every customer with a running plan that is not ending. Each goes once for each customer and each row of **Winter rest dates**, so a second run, or a customer who joins inside the window, sends nothing twice.

| Message | Trigger | Channels | PDF | Security tier |
| :--- | :--- | :--- | :--- | :--- |
| Winter Rest Heads-up | The daily job, from `closure_heads_up_days` (14) days before the closure starts | In-app, email, WhatsApp `winter_rest_heads_up` | No | None |
| Winter Rest Welcome Back | The daily job, in the last 7 days of the closure, only for a customer with a visit booked after it (the message names the date) | In-app, email, WhatsApp `winter_rest_welcome_back` | No | None |

Visit messages (Visit Tomorrow, Visit Done, Visit Moved, Visit Skipped, Visit Day Changed) also go by WhatsApp to the plan's "also tell" contact when the customer set one and confirmed they agreed (see [Pause, change or cancel your plan](pause-change-or-cancel-your-plan.md)).
