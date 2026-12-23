---
title: See your notifications
---
**Notifications** lists what happened lately with your visits, money, offers, referrals and account. When the portal is installed on your phone, the same messages can come as push notifications.

To find it: the bell on **Home** on a phone (`/portal/notifications`), or **Notifications** in the side menu on a computer.

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. Read your notifications

1. On a phone, tap the bell at the top of **Home**. On a computer, select **Notifications** in the side menu. Both open the same page, and the number on the bell is how many you have not read.
2. The newest are on top, grouped as **Today** and **Earlier**. A tinted row with a dot is unread. The top line counts them, for example **8 unread**, or says **You're all caught up**.
3. Select **All**, **Visits**, **Billing**, **Offers**, **Referrals** or **Account** to filter. On a phone, swipe the row of filters sideways.
4. Tap a row, or the action under it such as **Pay now**, **Update card**, **View visit** or **Review quote**. The row is marked read and the screen that settles it opens.
5. Select **Mark all read** to clear the count. It shows only while something is unread. The pen beside it opens **Notification settings**.

<img src="../images/guides/notification-list-phone-light.webp" alt="Notifications on a phone: 8 unread, Mark all read and a pen, filter chips, then Today with Quote sent and Review quote, Payment failed and Update card, Visit tomorrow and View visit">

<img src="../images/guides/notification-page-laptop-light.webp" alt="Notifications on a laptop: the dark side menu with the count 8, the filter chips and one card of tinted unread rows, each with an icon, a title, a line of text, the time and an action">

On a computer, a notification that arrives while the portal is open also shows as a small card at the top right. Select it to open its screen, or the cross to close it. It leaves by itself after a few seconds, and at most three show at once.

<img src="../images/guides/notification-toast-laptop-light.webp" alt="A card at the top right of the Notifications page saying Visit moved, the new date, Just now and View visit">

## 3. Get them as push notifications

1. Install the portal on your phone: [Add Evergro to your phone](add-evergro-to-your-phone.md).
2. Open Evergro from your home screen. **Home** shows **Know when the crew is coming**. Tap **Turn on notifications** and allow them when your phone asks. You can also do it later in **Account** > **Notification settings** with **Push notifications on this device**.
3. Choose which kinds come as a push under **Account** > **Notification settings** > **Push**. All are on except promotions.

> **Note:** On an iPhone (iOS 16.4 or later) push works only in the Evergro app on your home screen, not in a Safari tab. The switch says so when you open it in Safari.

## 4. For staff: how it works

Every message is a standard **Notification Log** for each login of the customer, with one **Notification Type** per kind. The list, the desktop card and the push read the same row, so they use the same words. A login gets one row per kind and record, so a job that runs twice sends nothing twice. A skip, a move request, a visit day change and a billing day change write a row each time. Frappe never emails these rows; email follows the customer's email settings.

| Notification Type | When | Push setting |
| :--- | :--- | :--- |
| Visit Tomorrow | 17:00 the day before an Upcoming visit | Visit reminders |
| Visit Moved | Staff accept or decline a reschedule request | Visit reminders |
| Visit Scheduled | New visits are made | Visit reminders |
| Visit Skipped | The customer skips a visit | Visit reminders |
| Visit Change Requested | The customer asks to move a visit | Visit reminders |
| Visit Day Changed | A property moves to a zone on another weekday | Visit reminders |
| Visit Done | A visit is saved as Completed | Visit completed |
| Quote Sent | A quotation is submitted for a customer with a login | Payment receipts and reminders |
| Pre-pay Lapsed | An unpaid Pre-pay order loses its discount | Payment receipts and reminders |
| Invoice Issued | A customer invoice is submitted (not a credit note) | Payment receipts and reminders |
| Payment Received | A payment towards an invoice is submitted (not the R1 card check) | Payment receipts and reminders |
| Card Saved | A card is saved | Payment receipts and reminders |
| Payment Failed | A card charge is declined | Payment receipts and reminders |
| Invoice Overdue | A **Dunning** is submitted, including the late fee | Payment receipts and reminders |
| Service Paused | An invoice is overdue by the pause days. It says the visits are on hold only when [the hold](hold-visits-when-overdue.md) is on | Payment receipts and reminders |
| Plan Started | A subscription starts | Payment receipts and reminders |
| Plan Changed | A subscription's plan changes | Payment receipts and reminders |
| Price Change | Staff send the notice of a price increase | Payment receipts and reminders |
| Billing Day Changed | The customer changes the billing day | Payment receipts and reminders |
| Card Expiring | Daily check, before the saved card expires | Payment receipts and reminders |
| Member Offer | Daily, once for each running offer for existing clients, only with promotions on | Promotions |
| Referral Added, Referral Active | A friend signs up through the link, and becomes a paying client | Referral updates |
| Referral Reward | A referral discount comes off an invoice | Referral updates |

The push uses our own keys (VAPID), made once by `bench migrate` and kept in **Evergro Portal Settings** > **Push notifications**; never change them, or every phone stops getting pushes until the customer turns them on again. Each browser that allows push is a **Web Push Subscription**. A browser that the push service no longer knows is deleted at the next push.

## 5. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| **Nothing new yet** | No event has happened for you yet | Nothing |
| The switch is greyed with "This browser cannot show notifications" | The browser has no push, or the site is not on https (the dev site) | Use the installed app on a phone, or Chrome, Edge or Firefox |
| "Notifications are blocked for Evergro" | You said no when the phone asked | Allow notifications for Evergro in the phone's settings, then turn the switch on |
| No push, but the list has the message | That kind is off under **Push**, or this device is not turned on | Check **Notification settings** |

A notification about an invoice that was later amended (for example with a late fee) opens the newest invoice and shows its amount, so an old notification never asks you to pay the old figure.

## 6. Related pages

- [Choose which messages you get](choose-your-notifications.md)
- [API methods](../reference/api.md#get_notifications)
- [Doctypes and fields](../reference/doctypes.md#web-push-subscription)
