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
| Welcome | `welcome` | Utility | Hi {{1}}, welcome to Evergro. {{2}} Your account: {{3}} We are glad to have you. |
| Quote Sent | `quote_sent` | Utility | Hi {{1}}, your quote is ready. {{2}} See it here: {{3}} Thank you. |
| Visit Tomorrow | `visit_tomorrow` | Utility | Hi {{1}}, a reminder from Evergro. {{2}} More here: {{3}} See you then. |
| Visit Done | `visit_done` | Utility | Hi {{1}}, your visit is done. {{2}} Details: {{3}} Thank you. |
| Visit Moved | `visit_moved` | Utility | Hi {{1}}, your visit has moved. {{2}} Your schedule: {{3}} Thank you. |
| Visit Skipped | `visit_skipped` | Utility | Hi {{1}}, your visit is skipped. {{2}} Your schedule: {{3}} Thank you. |
| Invoice Issued | `payment_link` | Utility | Hi {{1}}, your invoice is ready. {{2}} Pay here: {{3}} Thank you. |
| Payment Received | `payment_received` | Utility | Hi {{1}}, we received your payment. {{2}} Receipt: {{3}} Thank you. |
| Payment Failed | `payment_failed` | Utility | Hi {{1}}, your payment did not go through. {{2}} Fix it here: {{3}} Thank you. |
| Card Expiring | `card_expiring` | Utility | Hi {{1}}, your card is about to expire. {{2}} Update it here: {{3}} Thank you. |
| Plan Changed | `plan_changed` | Utility | Hi {{1}}, your plan has changed. {{2}} Your plan: {{3}} Thank you. |
| Plan Paused | `service_paused` | Utility | Hi {{1}}, your pause is confirmed. {{2}} Your plan: {{3}} Thank you. |
| Plan Cancelled | `service_cancelled` | Utility | Hi {{1}}, your plan is cancelled. {{2}} Your plan: {{3}} Thank you. |
| Plan Resume Reminder | `plan_resume_reminder` | Utility | Hi {{1}}, your pause ends soon. {{2}} Your plan: {{3}} Thank you. |
| Waitlist Joined | `waitlist_joined` | Utility | Hi {{1}}, you are on our waiting list. {{2}} Share it: {{3}} Thank you. |
| Area Opened | `area_opened` | Marketing | Hi {{1}}, we now visit your area. {{2}} Your price: {{3}} Thank you. |
| New Login | `security_new_device` | Utility | Hi {{1}}, a new device logged in. {{2}} Secure it: {{3}} Evergro |
| Password Changed | `security_password_changed` | Utility | Hi {{1}}, your password changed. {{2}} Secure it: {{3}} Evergro |

To change the words, edit the **WhatsApp Templates** record in Desk and submit it again to Meta. To switch a message on, open its **WhatsApp Notification** and clear **Disabled**.

## 4. Related

- [Messages catalogue](messages-catalogue.md)
