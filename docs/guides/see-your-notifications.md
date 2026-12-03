---
title: See your notifications
---
The bell lists what happened lately: the crew coming tomorrow, a visit done, an answer to a reschedule request, an invoice, a payment, an offer for you and news about friends you referred. When the portal is installed on your phone, the same messages can come as push notifications.

To find it: the bell on **Home** on a phone (`/portal/notifications`), or **Notifications** in the side menu on a computer.

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. Read your notifications

1. On a phone, tap the bell at the top of **Home**. The number on it is how many you have not read.
2. On a computer, select **Notifications** in the side menu. A panel slides out beside the menu.
3. The newest are on top, grouped as **Today**, **This week** and **Earlier**. A dot marks the ones you have not read, and **3 new** at the top counts them.
4. Tap a notification. It is marked read and opens its screen: the visit, your payments, your referrals or Home for an offer.
5. Select **Mark all read** to clear the count.

<img src="../images/guides/notification-list-phone-light.webp" alt="Notifications on a phone: a yellow 3 new pill and Mark all read, then Today with We're coming tomorrow and Thandi Mokoena used your link, This week with Visit completed, and Earlier with a read Invoice ready, each with an icon, a one-line summary and how long ago">

On a computer, press **Escape**, select the cross or click beside the panel to close it.

<img src="../images/guides/notification-panel-laptop-light.webp" alt="The Schedule screen on a laptop with the Notifications panel open beside the dark side menu, showing the same grouped list and the Notifications item in the menu with the count 3">

## 3. Get them as push notifications

1. Install the portal on your phone: [Add Evergro to your phone](add-evergro-to-your-phone.md).
2. Open Evergro from your home screen. **Home** shows **Know when the crew is coming**. Tap **Turn on notifications** and allow them when your phone asks. You can also do it later in **Account** > **Notification settings** with **Push notifications on this device**.
3. Choose which kinds come as a push under **Account** > **Notification settings** > **Push**. All are on except promotions.

> **Note:** On an iPhone (iOS 16.4 or later) push works only in the Evergro app on your home screen, not in a Safari tab. The switch says so when you open it in Safari.

## 4. For staff: how it works

Every message is a standard **Notification Log** for each login of the customer, with one **Notification Type** per kind (**Visit Tomorrow**, **Visit Done**, **Visit Moved**, **Invoice Issued**, **Payment Received**, **Member Offer**, **Referral Added**, **Referral Active**). The list and the push read the same row, and a login gets one row per kind and record, so a job that runs twice sends nothing twice. Frappe never emails these rows; email follows the customer's email settings.

| Event | When | Push setting |
| :--- | :--- | :--- |
| We're coming tomorrow | 17:00 the day before, for every Upcoming visit | Visit reminders |
| Visit completed | When a visit is saved as Completed | Visit completed |
| Visit moved, or We couldn't move your visit | When staff accept or decline a reschedule request | Visit reminders |
| Invoice ready | When a customer invoice is submitted (not a credit note) | Payment receipts and reminders |
| Payment received | When a payment towards an invoice is submitted (the R1 card check sends nothing) | Payment receipts and reminders |
| An offer's headline | Daily, once for each running offer for existing clients, only to customers with promotions on | Promotions |
| A friend used your link, A friend is now a client | When a friend signs up through the link, and the day they become a paying client | Referral updates |

The push uses our own keys (VAPID), made once by `bench migrate` and kept in **Evergro Portal Settings** > **Push notifications**; never change them, or every phone stops getting pushes until the customer turns them on again. Each browser that allows push is a **Web Push Subscription**. A browser that the push service no longer knows is deleted at the next push.

## 5. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| **Nothing new yet** | No event has happened for you yet | Nothing |
| The switch is greyed with "This browser cannot show notifications" | The browser has no push, or the site is not on https (the dev site) | Use the installed app on a phone, or Chrome, Edge or Firefox |
| "Notifications are blocked for Evergro" | You said no when the phone asked | Allow notifications for Evergro in the phone's settings, then turn the switch on |
| No push, but the list has the message | That kind is off under **Push**, or this device is not turned on | Check **Notification settings** |

## 6. Related pages

- [Choose which messages you get](choose-your-notifications.md)
- [API methods](../reference/api.md#get_notifications)
- [Doctypes and fields](../reference/doctypes.md#web-push-subscription)
