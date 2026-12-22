---
title: WhatsApp messages
---
Each WhatsApp message is two standard records of the `frappe_whatsapp` app: a **WhatsApp Templates** record and a **WhatsApp Notification** on the **Notification Log**. Every Notification ships **disabled**, so nothing is sent until you switch one on. That switch is the only one: there is no master switch, no quiet hours and no queue.

## 1. Before you start

- A WhatsApp Account for the business number exists and is the default outgoing account (WhatsApp Settings).
- Each template below is submitted to Meta with the same **Template name** and approved. The migrate adds the records here without contacting Meta, so the **ID** and **Status** stay empty until you submit.
- The messages are made by `portal/services/message_whatsapp.py` (`make_records`, run after every migrate). It adds what is missing and never changes a record that exists, so your switch and your edits stay.

## 2. How a message is sent

1. The portal writes a **Notification Log** for the customer's login (`notify()`), or for a message with no in-app copy (welcome, security, waitlist, area opened).
2. Before it is saved, the log gets four custom fields: **WhatsApp to** (the phone), **WhatsApp first name**, **WhatsApp text** (the sentence the in-app message already shows) and **WhatsApp link** (a full address).
3. The phone stays empty, so nothing is sent, when the customer has no mobile number or switched this kind off under **Account > Notifications > WhatsApp**. Security messages ignore the switches. A lead (waitlist, area opened) consented on the form and has no switches.
4. The **WhatsApp Notification** of the same type fires when the log is inserted, when it is enabled and the phone is set. It sends the template with the first name, text and link as `{{1}}`, `{{2}}` and `{{3}}`.

Marketing messages (area opened) go only to a person who asked to be told. The visit-done message ends with the Google review ask when the customer ticked promotions, once in 90 days.

## 3. The messages

Every body is `Hi {{1}}, ... {{2}} ... {{3}} ...` and ends in words, because Meta rejects a variable as the last thing. Sample values for the Meta submission: {{1}} = Thandi, {{2}} = Your visit is on Monday 4 May., {{3}} = https://example.com/portal.

| Notification | Template name | Meta category | Body |
| :--- | :--- | :--- | :--- |
| Welcome | `welcome` | Utility | Hi {{1}}, welcome to Evergro Landscapers. {{2}} Your portal: {{3}} We are glad to have you with us. |
| Quote Sent | `quote_sent` | Utility | Hi {{1}}, here is your Evergro quote. {{2}} View it here: {{3}} You do not need to log in. |
| Visit Tomorrow | `visit_tomorrow` | Utility | Hi {{1}}, a reminder from Evergro Landscapers. {{2}} Need to skip it? {{3}} See you then. |
| Visit Done | `visit_done` | Utility | Hi {{1}}, today's visit is done. {{2}} Photos and notes: {{3}} Thank you. |
| Visit Moved | `visit_moved` | Utility | Hi {{1}}, there is a change to your visit. {{2}} Your schedule: {{3}} Thank you. |
| Visit Skipped | `visit_skipped` | Utility | Hi {{1}}, we have skipped a visit for you. {{2}} Your schedule: {{3}} Thank you. |
| Invoice Issued | `payment_link` | Utility | Hi {{1}}, your Evergro invoice is ready. {{2}} View or pay it here: {{3}} Thank you. |
| Payment Received | `payment_received` | Utility | Hi {{1}}, thank you for your payment. {{2}} Your payments: {{3}} Thank you. |
| Payment Failed | `payment_failed` | Utility | Hi {{1}}, your card payment did not go through. {{2}} Pay here: {{3}} If you have already paid, thank you. |
| Card Expiring | `card_expiring` | Utility | Hi {{1}}, your card is about to expire. {{2}} Update it here: {{3}} Thank you. |
| Plan Changed | `plan_changed` | Utility | Hi {{1}}, your plan has changed. {{2}} Your plan: {{3}} Thank you. |
| Plan Paused | `plan_paused` | Utility | Hi {{1}}, your plan is paused. {{2}} Your plan: {{3}} Thank you. |
| Plan Resume Reminder | `plan_resume_reminder` | Utility | Hi {{1}}, your pause ends soon. {{2}} Confirm the date here: {{3}} Thank you. |
| Waitlist Joined | `waitlist_joined` | Utility | Hi {{1}}, you are on the Evergro waitlist. {{2}} Your link to share: {{3}} We will message you when we start in your area. |
| Area Opened | `area_opened` | Marketing | Hi {{1}}, good news from Evergro Landscapers. {{2}} See your price: {{3}} Reply STOP to stop offers. |
| New Login | `security_new_device` | Utility | Hi {{1}}, someone just logged in to your Evergro portal from a new device. {{2}} If it was not you, reset your password here: {{3}} and call us. |
| Password Changed | `security_password_changed` | Utility | Hi {{1}}, the password for your Evergro portal was just changed. {{2}} If it was not you, reset it here: {{3}} and call us. |

To change the words, edit the **WhatsApp Templates** record in Desk and submit it again to Meta. To switch a message on, open its **WhatsApp Notification** and clear **Disabled**.

## 4. Related

- [Messages catalogue](messages-catalogue.md)
