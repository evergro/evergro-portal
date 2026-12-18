---
title: WhatsApp templates
---
The portal sends WhatsApp messages through the `frappe_whatsapp` app, from a fixed list of Meta-approved templates. The messages are built but switched off: nothing is sent until you turn on the master switch.

## 1. Before you start

- A WhatsApp Account for the business number exists and is the default outgoing account (WhatsApp Settings). Production is linked to a test account today.
- Each template below is created in Desk as a **WhatsApp Templates** record with the same **Template name**, submitted to Meta and APPROVED.

## 2. The templates

The list lives in `portal/config/whatsapp_templates.json`, so it is reviewed in pull requests. The tone is one warm plain voice with at most one emoji. A variable is never the last word, because Meta rejects that.

| Template | Meta category | Body | Variables | Button | Security line |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `enquiry_received` | Utility | Hi {{1}}, thanks for your lawn quote request. We will message you as soon as we know whether we cut lawns in your area. There is nothing to do now. | {{1}} first_name | none | none |
| `waitlist_joined` | Utility | Hi {{1}}, we do not cut lawns in {{2}} yet, so you are on our waitlist. We open an area when {{3}} neighbours join, and {{4}} have so far. Know a neighbour? Their first cut is free when they join through this link: {{5}} Thank you for waiting. | {{1}} first_name, {{2}} suburb, {{3}} threshold, {{4}} count, {{5}} link | none | none |
| `area_opened` | Marketing | Good news {{1}}, we now cut lawns in {{2}}. Your details are saved, so you can see your price, add a card and start in two minutes: {{3}} Reply STOP to stop these messages. | {{1}} first_name, {{2}} suburb, {{3}} link | none | none |
| `welcome` | Utility | Welcome to Evergro, {{1}}. Your first visit is {{2}}. We will message you the day before and when we are on our way. You pay monthly in advance on the {{3}}, and you can pause or cancel in the portal any time. Log in here: {{4}} We are glad to have you. | {{1}} first_name, {{2}} date, {{3}} billing_day, {{4}} link | Open your portal | none |
| `referral_nudge` | Marketing | Hi {{1}}, enjoying your lawn? Share your link with a neighbour. You get 10% off your lawn visits for every friend who joins, and their first cut is free: {{2}} Reply STOP to stop these messages. | {{1}} first_name, {{2}} link | none | none |
| `referral_reward` | Utility | Hi {{1}}, your friend {{2}} joined Evergro, so you now get {{3}} off your lawn visits. Thank you for spreading the word. | {{1}} first_name, {{2}} friend_name, {{3}} discount | none | none |
| `quote_sent` | Utility | Hi {{1}}, your quote {{2}} is ready. See the price and accept it here: {{3}} Questions? Just reply to this message. | {{1}} first_name, {{2}} quote, {{3}} link | none | none |
| `quote_accepted` | Utility | Thanks {{1}}, quote {{2}} is accepted. We will message you your first visit date within {{3}} working days. Nothing else to do. | {{1}} first_name, {{2}} quote, {{3}} days | none | none |
| `visit_tomorrow` | Utility | Hi {{1}}, our crew is coming to your lawn tomorrow, {{2}}, in the {{3}}. Please make sure the gate is open. To change the visit, open the portal: {{4}} See you then. 🌿 | {{1}} first_name, {{2}} date, {{3}} time_window, {{4}} link | none | none |
| `visit_on_our_way` | Utility | Hi {{1}}, our crew is on the way and should arrive in about {{2}} minutes. See you soon. | {{1}} first_name, {{2}} minutes | none | none |
| `visit_done` | Utility | Hi {{1}}, today's visit is done. See the photos of your lawn here: {{2}} Thank you for choosing Evergro. | {{1}} first_name, {{2}} link | none | none |
| `visit_done_review` | Utility | Hi {{1}}, today's visit is done. See the photos of your lawn here: {{2}} If you are happy, a quick Google review helps us a lot: {{3}} Thank you for choosing Evergro. | {{1}} first_name, {{2}} link, {{3}} review_link | none | none |
| `visit_skipped` | Utility | Hi {{1}}, we could not do your visit on {{2}}. Your new visit is {{3}}. You do not need to do anything. Sorry for the trouble. | {{1}} first_name, {{2}} old_date, {{3}} new_date | none | none |
| `visit_rain_delay` | Utility | Hi {{1}}, rain stopped us on {{2}}, so your visit has moved to {{3}}. You do not need to do anything. Thank you for your patience. | {{1}} first_name, {{2}} old_date, {{3}} new_date | none | none |
| `visit_moved` | Utility | Hi {{1}}, your visit has moved from {{2}} to {{3}}. You can see it in your schedule here: {{4}} Thank you. | {{1}} first_name, {{2}} old_date, {{3}} new_date, {{4}} link | none | none |
| `payment_link` | Utility | Hi {{1}}, invoice {{2}} for R{{3}} is ready. Pay securely here: {{4}} Thank you. | {{1}} first_name, {{2}} invoice, {{3}} amount, {{4}} link | none | none |
| `payment_received` | Utility | Thanks {{1}}, we received your payment of R{{2}} for invoice {{3}}. Nothing else to do. Your receipt is here: {{4}} Have a lovely week. | {{1}} first_name, {{2}} amount, {{3}} invoice, {{4}} link | none | none |
| `payment_failed` | Utility | Hi {{1}}, your payment of R{{2}} for invoice {{3}} did not go through. Please pay or update your card here: {{4}} Thank you. | {{1}} first_name, {{2}} amount, {{3}} invoice, {{4}} link | none | none |
| `card_expiring` | Utility | Hi {{1}}, your card ending {{2}} expires at the end of {{3}}. Please update it here so your payments keep working: {{4}} Thank you. | {{1}} first_name, {{2}} card_last4, {{3}} month, {{4}} link | none | none |
| `plan_changed` | Utility | Hi {{1}}, your plan is now {{2}}, from {{3}}. You can see it in your portal: {{4}} If this wasn't you, change your password or contact us straight away. | {{1}} first_name, {{2}} plan, {{3}} from_date, {{4}} link | none | short line |
| `service_paused` | Utility | Hi {{1}}, your service is paused until {{2}}. Your last visit is {{3}}. You can resume any time in the portal. If this wasn't you, change your password or contact us straight away. | {{1}} first_name, {{2}} resume_date, {{3}} last_date | none | short line |
| `service_cancelled` | Utility | Hi {{1}}, your service is cancelled. Your last bill covers until {{2}}, and we keep cutting until then. Wasn't you? Reset your password now at {{3}} and call us on {{4}} so we can secure your account. | {{1}} first_name, {{2}} last_date, {{3}} portal_url, {{4}} support_phone | none | long line |
| `security_password_changed` | Utility | Hi {{1}}, your Evergro password was changed. Wasn't you? Reset your password now at {{2}} and call us on {{3}} so we can secure your account. | {{1}} first_name, {{2}} portal_url, {{3}} support_phone | none | long line |
| `security_new_device` | Utility | Hi {{1}}, someone logged in to your Evergro account from a new device. Wasn't you? Reset your password now at {{2}} and call us on {{3}} so we can secure your account. | {{1}} first_name, {{2}} portal_url, {{3}} support_phone | none | long line |
| `security_card_changed` | Utility | Hi {{1}}, a card was {{2}} on your Evergro account. Wasn't you? Reset your password now at {{3}} and call us on {{4}} so we can secure your account. | {{1}} first_name, {{2}} change, {{3}} portal_url, {{4}} support_phone | none | long line |
| `security_contact_changed` | Utility | Hi {{1}}, the {{2}} on your Evergro account was changed. Wasn't you? Reset your password now at {{3}} and call us on {{4}} so we can secure your account. | {{1}} first_name, {{2}} detail, {{3}} portal_url, {{4}} support_phone | none | long line |

Sample values for the Meta submission:

- `enquiry_received`: {{1}} = Thandi
- `waitlist_joined`: {{1}} = Thandi, {{2}} = Linden, {{3}} = 8, {{4}} = 5, {{5}} = https://example.com/x
- `area_opened`: {{1}} = Thandi, {{2}} = Linden, {{3}} = https://example.com/x
- `welcome`: {{1}} = Thandi, {{2}} = Tuesday 5 May, {{3}} = 1st, {{4}} = https://example.com/x
- `referral_nudge`: {{1}} = Thandi, {{2}} = https://example.com/x
- `referral_reward`: {{1}} = Thandi, {{2}} = Sipho, {{3}} = 10%
- `quote_sent`: {{1}} = Thandi, {{2}} = QTN-0042, {{3}} = https://example.com/x
- `quote_accepted`: {{1}} = Thandi, {{2}} = QTN-0042, {{3}} = 2
- `visit_tomorrow`: {{1}} = Thandi, {{2}} = Tuesday 5 May, {{3}} = morning, {{4}} = https://example.com/x
- `visit_on_our_way`: {{1}} = Thandi, {{2}} = 20
- `visit_done`: {{1}} = Thandi, {{2}} = https://example.com/x
- `visit_done_review`: {{1}} = Thandi, {{2}} = https://example.com/x, {{3}} = https://g.page/r/example/review
- `visit_skipped`: {{1}} = Thandi, {{2}} = Monday 4 May, {{3}} = Wednesday 6 May
- `visit_rain_delay`: {{1}} = Thandi, {{2}} = Monday 4 May, {{3}} = Wednesday 6 May
- `visit_moved`: {{1}} = Thandi, {{2}} = Monday 4 May, {{3}} = Wednesday 6 May, {{4}} = https://example.com/x
- `payment_link`: {{1}} = Thandi, {{2}} = SINV-0042, {{3}} = 850, {{4}} = https://example.com/x
- `payment_received`: {{1}} = Thandi, {{2}} = 850, {{3}} = SINV-0042, {{4}} = https://example.com/x
- `payment_failed`: {{1}} = Thandi, {{2}} = 850, {{3}} = SINV-0042, {{4}} = https://example.com/x
- `card_expiring`: {{1}} = Thandi, {{2}} = 4242, {{3}} = May, {{4}} = https://example.com/x
- `plan_changed`: {{1}} = Thandi, {{2}} = Weekly lawn care, {{3}} = 1 June, {{4}} = https://example.com/x
- `service_paused`: {{1}} = Thandi, {{2}} = 1 September, {{3}} = 31 May
- `service_cancelled`: {{1}} = Thandi, {{2}} = 31 May, {{3}} = https://erp.example.co.za/portal, {{4}} = 082 000 0000
- `security_password_changed`: {{1}} = Thandi, {{2}} = https://erp.example.co.za/portal, {{3}} = 082 000 0000
- `security_new_device`: {{1}} = Thandi, {{2}} = https://erp.example.co.za/portal, {{3}} = 082 000 0000
- `security_card_changed`: {{1}} = Thandi, {{2}} = added, {{3}} = https://erp.example.co.za/portal, {{4}} = 082 000 0000
- `security_contact_changed`: {{1}} = Thandi, {{2}} = cell number, {{3}} = https://erp.example.co.za/portal, {{4}} = 082 000 0000

## 3. When a message is sent

Every message goes through `portal.services.whatsapp.send_template`, and `notify()` in `customer_notifications.py` calls it for the kinds that have a template. In this order:

1. The customer has a phone number (on the Customer, or on a login) that looks like a mobile number.
2. The customer allows it: **Account** > **Notifications** > **WhatsApp**. A customer who never opened that screen has the defaults (reminders, completed, invoices and referrals on; promotions off). **Marketing** templates use the **Promotions** switch, so they need the explicit tick. Security templates skip these switches.
3. The master switch **Send WhatsApp messages** in **Evergro Portal Settings** > **Messages**. Off writes a Comment called "WhatsApp dry run" on the record: the template, the phone masked to its last three digits and the time it would have been sent. Nothing else is stored.
4. The quiet hours **WhatsApp sends from** and **until** (default 07:00 to 19:00, South Africa time). Outside them a message is held as a Comment called "WhatsApp queued" and sent by a job that runs every 15 minutes once the window opens. Security messages ignore the hours.
5. The message is created as a **WhatsApp Message**, which frappe_whatsapp sends and tracks.

A missing variable, a missing template record or a Meta error writes an Error Log with the template name and the customer, never the phone or the text, and the rest of the work (the Notification Log, the payment) goes on.

> **Note:** A message to a waitlisted lead (not yet a customer) is not sent by `notify()`. Whoever sends it checks the consent the lead gave when joining.

## 4. Security lines

The sensitive templates (password, new device, card, contact details, cancel) carry the long line with the portal address and support phone, which come from the settings. The plan, pause and similar templates carry the short line. The line is part of the approved text, so changing the wording means submitting a new template.

## 5. Related pages

- [Choose your notifications](choose-your-notifications.md)
- [See your notifications](see-your-notifications.md)
