---
title: Choose which messages you get
---
In **Account** > **Notification settings** a customer chooses which messages they get by email, by WhatsApp and as a push on their phone. Each channel has five switches, and one **Save changes** button saves them together. The choice is stored for the customer, not the person, so everyone who logs in to that customer sees the same switches.

To find it: **Account** > **Notification settings** (`/portal/account/notifications`).

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. Change the switches

1. Select **Account**, then **Notification settings**.
2. Select **Emails**, **WhatsApp** or **Push**.
3. Switch each kind of message on or off: visit reminders, visit completed, payment receipts and reminders, promotions, referral updates.
4. Select **Save changes**. The page says **Preference saved**.

<img src="../images/guides/notifications-phone-light.webp" alt="Notification settings on a phone: a card with the greyed switch Push notifications on this device and the reason This browser cannot show notifications, then the rows Emails, WhatsApp and Push">

<img src="../images/guides/notifications-email-phone-light.webp" alt="Email notifications on a phone: five switches, with Promotions off and the other four on, and the Save changes button under them">

A customer who has never opened a channel gets the defaults: everything on except promotions. Push is off until **Push notifications on this device** is turned on; the first device then saves the same defaults for **Push** ([See your notifications](see-your-notifications.md#3-get-them-as-push-notifications)). **Save changes** stays disabled until a switch changes. Leaving the page with an unsaved change asks first.

## 3. For staff: what the choice does today

The choice is stored on the **Customer Notification Setting** doctype, one record for each customer and channel, named `<customer>-<channel>`. Only the payment receipt (kind `invoices`, channel `Email`) reads it today, through `frappe_paystack` (spec 018), and payment reminders will. The customer sees this switch as **Payment receipts and reminders**. The invoice email (the pay link, the plain invoice for Commercial customers and the card notice, "your card will be charged") and the portal invite are always sent, whatever the switches say, because a customer must always be told what they owe and be able to get in. The code that sends any other message (a Frappe Notification, or n8n) must call `portal.services.notifications.is_message_allowed(customer, channel, kind)` first. It returns `True` or `False`, and a customer with no record gets the defaults. `channel` is `Email`, `WhatsApp` or `Push` (the portal's own push events ask it themselves, spec 044). `kind` is `reminders`, `completed`, `invoices`, `promotions` or `referrals`. Each new sender adds that call.

Where the call goes (checked on 2026-11-30): the only customer email Notification on the site is **Payment Received - Thank You** (frappe_paystack), and `frappe_whatsapp` is installed but sends nothing to customers yet. Each sender's own spec adds the call.

## 4. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| **Something went wrong** | The request failed | Select **Try again** |
| **We could not save** | The save failed | Try again. If it keeps failing, ask staff to check the error log |
| A switch you saved shows the old value | You saved a different channel | Check you are on **Emails** or **WhatsApp**, whichever you meant |

## 5. Related pages

- [API methods](../reference/api.md#get_notification_settings)
- [Doctypes and fields](../reference/doctypes.md#customer-notification-setting)
