---
title: Every message we send a customer
---
This page lists every email, Notification, in-app message and WhatsApp message the customer journey sends: what starts it, which channel carries it, whether it has a PDF, whether its button works without a login, how strong its security line is and whether it ships on. Staff read it to find the right place to edit a message. It follows spec 061 (Decisions 34 to 41).

## 1. How the messages are built

| Part | Where it lives | Notes |
| :--- | :--- | :--- |
| In-app message and push | `notify()` in `portal/services/customer_notifications.py` | Writes one **Notification Log** per login. Always on. The bell reads it |
| Email that is a **Notification** | Desk > **Notification** list | Staff edit the subject, words and button here. Every new one ships off (`enabled = 0`) |
| Email that is an **Email Template** | Desk > **Email Template** list | Used where the body is computed or holds a one-time link, so a Notification cannot send it |
| Security line | Email Templates **Security Line Sensitive** and **Security Line Standard** | One place to edit. A message adds it with `{{ get_security_line("sensitive") }}` or `{{ get_security_line("standard") }}` |
| Header, sender card and footer | `portal/templates/emails/standard.html`, the wrapper of every email of the site (spec 068) | Records hold the wording only. See [The shell around every email](#the-shell-around-every-email) |
| Button | `get_button(label, url)`, and `get_secondary_button(label, url)` for a second thing to do | The brand's dark green, so the colour is in one place |
| Body blocks | `get_heading(text)`, `get_preheader(text)`, `get_summary_box(rows, heading)`, `get_steps(list, heading)`, `get_panel(heading, text, button_label, button_url)`, and for mail sent by hand `get_button_by_hand(label, url)` and `get_summary_lines(rows, heading)` | Jinja methods in `portal/services/message_blocks.py`. They escape what they are given. A summary row without a value is left out |
| Phone and portal address in the security line | **Evergro Portal Settings** > **Messages** > `support_phone`, `portal_url` | When `support_phone` is empty the line uses the default Company's phone |
| WhatsApp | A **WhatsApp Notification** and a **WhatsApp Templates** record for each message, made by `portal/services/message_whatsapp.py` | Every WhatsApp Notification ships disabled. See [WhatsApp messages](whatsapp-templates.md) |

### The shell around every email

Every email of the site, also staff mail, gets the same dark green header (the icon on the left, the logo on the right, the slogan), a yellow line, the message, a grey sender card, and a footer with the address, phone, email, social links and this year's copyright. The address and email come from the default Company (the address else from **Website Settings**), and the phone from `support_phone`, else the Company. The card's website is the Company's **Website**. A detail that is not filled in is left out.

- The logos are always the white ones. The **Brand Logo** of an **Email Account** is not used, because a dark one cannot be read on the green header.
- A message that brings its own Evergro header, team card or footer (production's older templates, the emails of `frappe_paystack`, a staff signature) loses them when it is sent, and gets the ones of the shell (`portal/services/email_design.py`). So every email looks the same, and a change to the header or footer is made in one place: `evergro_header.html`, `evergro_footer.html`. A person's card stays, and quoted history in a reply is not touched.
- The sender card is the team's. The quote emails show the person who made the quote instead, with `{{ get_sender_card(doc) }}`. No message has a typed sign-off.
- The Email Account's footer, the unsubscribe link and the open tracking stay below our footer. "Sent via ERPNext" is switched off once, with **System Settings** > **Disable Standard Email Footer** (patch `hide_sent_via_footer`, and on a new install); staff can switch it back on.

Screenshots of every shipped email are in [`specs/assets/068/shots/`](../../specs/assets/068/shots/), made by `specs/assets/068/render_emails.py`.

### Staff email signatures

An enabled staff user with an empty **Email Signature** (User > **Email Signature**) is given one when the User is saved: initials, full name, "Client Services | Evergro Landscapers", the website and the footer. The title is **Evergro Portal Settings** > **Messages** > **Staff signature title**.

A signature that has any content is never written over, so a changed name or title does not reach it by itself. To write it again, empty **Email Signature** and save the User.

The Desk's email editor shows a signature without its layout. When the email is sent, the stored layout is put back, as long as the signature's words were not changed in the editor.

### How a Notification sends an email and records it

Frappe v15 `Notification.send_an_email` already makes a **Communication** before it queues the mail (`communication_type = Automated Message`), so no hook on the sender is needed. Our Notifications on a **Notification Log** (the `notify()` kinds) need two small hooks, both in `portal/services/message_email.py`:

1. `Notification Log` `before_insert` fills the custom field `custom_email_to` with the login's address, but only when the customer takes this kind by email (the customer's **Emails** switches, `is_message_allowed`). The Notification's recipient is that field, so a customer who switched the kind off gets the bell and no email. A card change ignores the switch, because it is how a customer finds out it was not them.
2. `Communication` `before_insert` points the Communication at the **Customer**, so staff see what the customer was told on the customer's timeline.

The app ships each Notification and Email Template in `portal/records/` and makes it only when the site does not have it (`portal/services/shipped_records.py`). A migrate never writes over it, so edit the words and the on or off switch in Desk. A wording change made in the app reaches an existing site only through a patch. `send_branded_messages` (spec 068) rewrites the subject and body of a record that still holds a text the app shipped (kept in `portal/patches/*_originals.json`); a record staff edited, and every on or off switch, is left alone. Every shipped email is written out in [`specs/assets/068/rendered-emails.md`](../../specs/assets/068/rendered-emails.md).

### PDF and link rules

- A PDF is attached only to the invoice, the receipt, the sent quote and the accepted quote. A reminder, a notice, the welcome, the waitlist message and every visit message carry none.
- The button is a general link that works without a login where one exists: the quote key link (`/quote/<name>?key=`), the Paystack pay link, the receipt link. Where none exists the button is a portal link. A guest who opens `/portal/...` is sent to `/login?redirect-to=<that path>` and back to the page after logging in (`portal/www/portal/index.py`, tested in `test_indexing.py`).

## 2. Emails that are Notifications (portal)

All ship off. **Security** is the tier of the line at the foot: **long** is the sensitive line with an action and a number, **short** is the standard line, **none** has no line because nothing about the account changed.

| Notification | Trigger | Channel | PDF | General link | Security | Default |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Enquiry Received | The contact form, or a quote request from an offer page that is not waitlisted (`portal_enquiry_received`, called by `lead_messages.send_enquiry_received`). | Email | No | Yes, the services page | none | Off |
| Waitlist Joined | An offer request from a pin outside every zone makes the lead join the waitlist, once, after its property is saved (`portal_waitlist_joined`). Also a WhatsApp, `waitlist_joined`, with the count in its text. Says "X of N neighbours" from the setting, without promising to open the area at that number. The button shares on WhatsApp | Email | No | Yes, the running referral offer (a lead has no referral code of its own: the Customer Referral needs a customer) | none | Off |
| Quote Sent | A Quotation is submitted with a contact email | Email | Yes | Yes, the quote key link | none | Off |
| Quote Accepted | The customer accepts on the quote page (`portal_quote_accepted`) | Email | Yes | Yes, the quote key link | none | Off |
| Quote Follow-up Day 1, Day 3, Day 7 | Days after an Open quote (spec 020) | Email | No | Yes, the quote key link | none | Off |
| Pre-pay Discount Lapsed | An unpaid Pre-pay order loses its discount (spec 050) | Email | No | Yes, the quote key link | none | **On** (it was on before spec 061) |
| Plan Changed | Notification Log of kind Plan Changed | Email | No | No, portal link | short | Off |
| Price Change | Staff select **Send notice** on a submitted Price Increase (spec 070) | Email, WhatsApp `price_change` | No | No, portal link | short | Off |
| Billing Day Changed | Notification Log of kind Billing Day Changed | Email | No | No, portal link | short | Off |
| Visit Day Changed | Notification Log of kind Visit Day Changed (a property moved to a zone with another weekday). When on, it replaces the older Email Template **Visit day change** | Email | No | No, portal link | short | Off |
| Card Saved | Notification Log of kind Card Saved (a card is saved or changed) | Email | No | No, portal link | **long** | Off |
| Card Expiring | Notification Log of kind Card Expiring | Email | No | No, portal link | none | Off |
| Payment Failed | Notification Log of kind Payment Failed | Email | No | No, portal checkout (asks to log in, then returns) | none | Off |
| Service Paused | Notification Log of kind Service Paused (overdue invoice). It speaks of a hold only when the notice's title is "Visits on hold", else of an overdue payment | Email | No | No, portal checkout | none | Off |
| Referral Reward Earned | Notification Log of kind Referral Reward | Email | No | No, portal link | none | Off |
| Friend Started Paying | Notification Log of kind Referral Active | Email | No | No, portal link | none | Off |
| Password Changed | `login_security.update_password`, which wraps Frappe's own `update_password` (override_whitelisted_methods), so a reset by email link and a change in the portal both send it, once. Failure is logged and never blocks the change | Email, WhatsApp `security_password_changed` | No | Yes, the portal address | **long** | Off |
| New Login | The `on_login` hook (`login_security.check_new_device`) when a customer logs in from a device not seen before, by password or by login link. Never the first login, never staff | Email, WhatsApp `security_new_device` | No | Yes, the login page | **long** | Off |
| Visit Moved | Staff move a visit with a reason (the **Reschedule** button on a Service Visit), or accept a customer's request. Says the new date and the reason | Email, WhatsApp `visit_moved` | No | No, portal link | none | Off |
| Visit Done | Notification Log of kind Visit Done. Ends with the Google review button, see section 7 | Email, WhatsApp `visit_done` | No | No, portal link | none | Off |

## 3. Emails that stay Email Templates

| Email Template | Trigger | Channel | PDF | General link | Security | Default | Why it is not a Notification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Portal Invite | Staff **Invite** in Desk (`portal/services/rollout.py`) | Email | No | Yes, the set-password link | none | On (staff action) | Its body holds a one-time set-password link that is removed from the stored Communication |
| Welcome | `welcome_email.send_welcome_to_customer`, once, when a customer with a plan has a saved card and a submitted payment, whichever came last, and only for a customer whose first Subscription was made on or after **Welcome customers from** (Evergro Portal Settings, 21 December 2026) (hooks on Paystack Customer Authorization after insert and Payment Entry on submit). Also a WhatsApp, `welcome` | Email | No | Yes, the set-password link | none | Sent once | The same one-time link, redacted the same way |
| Area Opened | Staff open a Route Zone, press **Send area-open messages**, read the preview and approve (`area_open.approve`). One email and WhatsApp (`area_opened`) for each waitlisted lead inside the zone, once for each zone | Email | No | Yes, the resume link `/offer/<campaign>?resume=<token>` (no login, hashed, 30 days) | none | Sent only on approval | A staff-approved batch. The stored copy and the queued mail have the token taken out |
| Evergro Campaign Offer | A staff member copies it into an email to leads | Email | No | Yes, the offer link | none | Staff action | Staff send it by hand to a list |
| Visit day change | Old zone-change email (`zone_change.send_notice`) | Email | No | No | none | On until the Notification **Visit Day Changed** is switched on | Kept so nothing stops; it steps aside once the Notification is on |
| Security Line Sensitive, Security Line Standard | Included by the Notifications above | Part of an email | No | | | | They are blocks, not messages |

## 4. Emails from `frappe_paystack`

`frappe_paystack` works without the portal, so it has its own emails and does not call the portal's blocks. The invoice emails are Jinja files in `frappe_paystack/templates/emails/`. The three payment reminders and the notice before an overdue card charge are **Notifications** (**Payment Reminder 1**, **2**, **3 (Final)**, **Card Charge Notice**), so staff edit their words in Desk. Every one is a Communication on its document.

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

### Send one by hand

Staff can send the same words to one customer. Open the document, press **Email**, pick the **Email Template** and check the text before sending. A pay link shows only when the invoice or Dunning already has one open; press the Paystack button first if it has none. The portal's own send-by-hand templates are plain lines with a bold link, because the Desk's editor breaks tables and shows hidden preview text. Your signature brings the sender card and the footer.

| Email Template | Open this document |
| :--- | :--- |
| Payment Reminder 1, 2 and 3 Final (send by hand) | Dunning or Sales Invoice |
| Card Charge Notice (send by hand) | Sales Invoice or Sales Order |
| Invoice Ready (send by hand), Payment Failed (send by hand) | Sales Invoice |
| Service Paused (send by hand) | Sales Invoice |
| Payment Received (send by hand) | Payment Entry |
| Quote Ready (send by hand), Quote Follow-up (send by hand) | Quotation |

## 5. Emails that are Frappe's own

| Email | Where it is made | Notes |
| :--- | :--- | :--- |
| Reset your password | Frappe's `frappe/templates/emails/password_reset.html` | Not a Notification. The set-password link is the point of the email |
| Login from a new device | **New Login** (above) | Built on the `on_login` hook. The device is a hash of the device and browser family, kept as an Info Comment on the User |
| Password changed | **Password Changed** (above) | Built by wrapping `frappe.core.doctype.user.user.update_password`, so it covers the reset by email link too |
| Login link | Frappe's `login_with_email_link` template, from `portal.services.login_link.send_login_link` | System Settings: link on, 15 minutes. Frappe's words, not a Notification |

## 6. In-app messages (Notification Log kinds)

Every kind writes a Notification Log and a push (when the customer allows it). The WhatsApp column is the **WhatsApp Notification** of that name, which ships disabled (see [WhatsApp messages](whatsapp-templates.md)).

| Kind | Setting | Email Notification | WhatsApp template |
| :--- | :--- | :--- | :--- |
| Visit Tomorrow | reminders | None | visit_tomorrow |
| Visit Done | completed | None | visit_done |
| Visit Moved | reminders | None | visit_moved |
| Visit Scheduled | reminders | None | None |
| Visit Skipped | reminders | None | visit_skipped |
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
| Plan Started | invoices | None. The welcome covers it | None |
| Plan Changed | invoices | Plan Changed | plan_changed |
| Price Change | invoices | Price Change | price_change |
| Billing Day Changed | invoices | Billing Day Changed | None |
| Service Paused | invoices | Service Paused | None |
| Member Offer | promotions | None | None |
| Referral Added | referrals | None | None |
| Referral Active | referrals | Friend Started Paying | None |
| Referral Reward | referrals | Referral Reward Earned | None |

## 7. Messages with no WhatsApp

Visit Scheduled, Visit Change Requested, Visit Day Changed, Invoice Overdue, Card Saved, Pre-pay Lapsed, Plan Started, Billing Day Changed, Service Paused, Plan Resumed, Member Offer and the referral kinds have no WhatsApp: there is no WhatsApp Notification for them, so their logs never get a phone. A message with a WhatsApp is switched on by enabling its WhatsApp Notification. Every Notification (email) and every WhatsApp Notification ships disabled, except the ones that were on before spec 061 (**Pre-pay Discount Lapsed** and the quote follow-ups, as listed above).

## 8. Related pages

- [Choose which messages you get](choose-your-notifications.md)
- [See your notifications](see-your-notifications.md)
- [Invite customers to the portal](invite-customers-to-the-portal.md)
- [WhatsApp messages](whatsapp-templates.md)

## 7. The Google review ask

One button, **Rate us on Google**, to the Company's `custom_google_review_url` (spec 039). `review_ask.get_review_link` decides, in this order: the link and **Days between review asks** (`review_ask_days`, Evergro Portal Settings > Messages, 90, 0 switches it off) are set; the customer allows promotions on that channel; no invoice is overdue, no payment failed since the last good one, and (for a receipt) the payment was not late; the customer was not asked in the last `review_ask_days` days. The ask is written as an Info Comment on the Customer, one per event, so the email and the WhatsApp of one visit share it.

| Message | How the button gets in |
| :--- | :--- |
| Visit Done email | `{{ get_review_ask(doc.for_user, doc.document_type, doc.document_name) }}` in the Notification |
| Visit Done WhatsApp | The review ask and link are added to the message text when the ask is allowed |
| Receipt email (frappe_paystack **Payment Received - Thank You**) | Not edited from this repo. A later paystack change adds `{{ get_review_ask(doc.party, "Payment Entry", doc.name, doc.name) }}` below its button. The Jinja method already exists and returns nothing when the ask is not allowed |

## 8. Pause and cancel (spec 061 Phase 6)

All of these are Notifications on the Notification Log, shipped off, with a WhatsApp Notification of the same name.

| Message | Trigger | Channels | PDF | Security tier |
| :--- | :--- | :--- | :--- | :--- |
| Plan Paused | The customer confirms a pause | In-app, email, WhatsApp `plan_paused` | No | Standard |
| Plan Resumed | The customer cancels a pause that has not started, or restarts a running pause early | In-app, email | No | Standard |
| Plan Resume Reminder | Daily job, `pause_reminder_days` before the restart | In-app, email, WhatsApp `plan_resume_reminder` | No | None |
| Plan Changed | The customer confirms a change (the daily job that applies it sends nothing) | In-app, email, WhatsApp `plan_changed` | No | Standard |
| Plan Cancelled | Not sent today: the portal has no customer cancel (spec 065). The type stays for a staff-started message | In-app only (the email Notification and WhatsApp template went in spec 066) | No | Sensitive |
