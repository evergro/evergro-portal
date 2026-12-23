---
title: WhatsApp messages
---
Each WhatsApp message is two standard records of the `frappe_whatsapp` app: a **WhatsApp Templates** record and a **WhatsApp Notification** on the **Notification Log**. Every Notification ships **disabled**, so nothing is sent until you switch one on. That switch is the only one: there is no master switch, no quiet hours and no queue.

Every message as it looks on a phone, and the conversation after each button, is in [rendered-whatsapp.md](../../specs/assets/068/rendered-whatsapp.md).

## 1. Before you start

- Only a user with the **Script Manager** role can open **WhatsApp Notification** (the `frappe_whatsapp` app's own permission). System Manager and the sales roles cannot, so they cannot see which messages are on.
- A WhatsApp Account for the business number exists and is the default outgoing account (WhatsApp Settings). Run `bench migrate` after you make it, so the "change my quote" form is added.
- The templates and Notifications are added by `portal/services/whatsapp/records.py` after every migrate. It adds what is missing and never changes a record that exists, so your switch and your edits stay. It does not contact Meta, so **ID** and **Status** stay empty until you submit.
- The buttons carry the address of the site the records were made on. Check that it is the live address before you submit.
- The review message is added only when the company has a Google review address.

## 2. Submit to Meta

Saving an existing template record in Desk does not submit it: `frappe_whatsapp` submits only a new record.

1. In WhatsApp Manager, create each template with the same **name**, language `en`, category, header, body, footer and buttons as the record here, then use **Fetch templates** in Desk.
2. `quote_sent` has a document header, so Meta asks for a sample PDF. Upload any quote PDF.
3. **The form**: open the WhatsApp Flow `quote_change_request`, press **Create on WhatsApp**, preview it, then **Publish**. Until it is published the portal asks the question as plain text.

## 3. How a message is sent

1. The portal writes a **Notification Log** for the customer's login, or for a message with no in-app copy (welcome, security, waitlist, area opened, quote follow-up).
2. The log gets the phone, the first name, the sentence and the end of the button's address (custom fields **WhatsApp ...**).
3. The phone stays empty, so nothing is sent, when the customer has no mobile number or switched this kind off under **Account > Notifications > WhatsApp**. Security messages ignore the switches.
4. The **WhatsApp Notification** of the same type fires when the log is inserted, when it is enabled and the phone is set.

A link to another website goes through `/api/method/portal.api.whatsapp.open_link`, which only follows addresses this site signed.

**Marketing templates need STOP handling.** `quote_follow_up_day_*`, `visit_done_review`, `waitlist_joined` and `area_opened` are sent only when the `evergro_whatsapp` app is installed (it handles STOP) and the number has not opted out. Otherwise they are skipped without an error, even when the Notification is on.

## 4. The messages

| Template | Notification | Category | When |
| :--- | :--- | :--- | :--- |
| `welcome` | Welcome | Utility | A new customer |
| `quote_sent` | Quote Sent | Utility | A quote is submitted. PDF header, button to the quote without a login |
| `visit_tomorrow` | Visit Tomorrow | Utility | The evening before a visit |
| `visit_done` | Visit Done | Utility | A visit is completed |
| `visit_done_review` | Visit Done Review | Marketing | Instead of `visit_done`, when this is on and the customer may be asked for a review |
| `visit_moved` | Visit Moved | Utility | A visit moved |
| `visit_skipped` | Visit Skipped | Utility | A visit skipped or a plan ended |
| `payment_link` | Invoice Issued | Utility | A new invoice. It does not ask for payment when the saved card will be charged |
| `payment_received` | Payment Received | Utility | A payment |
| `payment_failed` | Payment Failed | Utility | A card charge failed |
| `card_expiring` | Card Expiring | Utility | A saved card is about to expire |
| `plan_changed` | Plan Changed | Utility | A plan change |
| `price_change` | Price Change | Utility | Staff send the notice of a price increase |
| `plan_paused` | Plan Paused | Utility | A pause |
| `plan_resume_reminder` | Plan Resume Reminder | Utility | A pause is about to end |
| `waitlist_joined` | Waitlist Joined | Marketing | A lead joins the waitlist |
| `area_opened` | Area Opened | Marketing | Staff tell waiting people their area is open |
| `security_new_device` | New Login | Utility | A login from a new device |
| `security_password_changed` | Password Changed | Utility | A password change |
| `quote_follow_up_day_1`, `_3`, `_7` | Quote Follow-up Day 1, 3, 7 | Marketing | Signed by the person who made the quote |
| `quote_follow_up_day_1_team`, `_3_team`, `_7_team` | Quote Follow-up Day 1, 3, 7 Team | Marketing | Signed by the team |

The words are in `portal/services/whatsapp/wording.py`. To change a template after it is approved, edit the record in Desk and submit it again.

## 5. Quote follow-ups and replies

A job runs at 10:00 and takes the same quotes as the email follow-ups: submitted, **Open**, no subscription, dated 1, 3 or 7 days ago. Each goes once for a quote and day, to the quote's contact number, else the customer's or lead's. A customer who switched off **invoices** on WhatsApp gets none. Switch on both the person and the team Notification of a day.

The customer can tap a button:

- **Change something** sends the form, or the question. You get a ToDo and a comment on the quote with their words.
- **Not now** sends the list of reasons. The choice declines the quote and records the reason.

Any answer sets the quote to **Replied**, which stops both the WhatsApp and the email follow-ups. The quote can still be accepted.

The portal acts on a tap, or a swipe reply, to one of our messages about that quote, from the number we sent it to. Plain text typed without swiping counts too when all of this is true:

- the newest message anyone sent that number (us, staff or a bot) is our question: what to change, the form, "Something else", "Too expensive", "I did not get it right", or "already accepted" and "has run out";
- it was sent less than 24 hours ago;
- the text is not STOP or START, not a complaint, billing problem or request for a person (the hub's words), and the number is not a supplier's or staff member's.

One answer is taken for each question. Thanks or an emoji alone is not an answer: nothing is sent and the question stays open. With two open quotes, the one we asked about last gets the answer, and a later follow-up ends the question. Everything else is ordinary chat for staff or the chatbot.

ERPNext would set an answered quote back to **Open** when it works the status out again, for example when its Sales Order is cancelled. The portal keeps it **Replied**.

## 6. Related

- [Messages catalogue](messages-catalogue.md)
