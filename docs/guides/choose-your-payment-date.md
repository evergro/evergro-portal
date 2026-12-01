---
title: Choose your billing date
---
Every customer has one billing date: the day of the month their subscription invoices fall due and their saved card is charged. Staff can set it in Desk, and you can change it in the portal within a few limits.

To find it: **Account** > **Payments** (`/portal/account/payments`), the **Billing date** card under the list.

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).
- You have a saved card ([Update your card](update-your-card.md)), because the card is charged on your billing date.

## 2. See your billing date

The picker shows your billing day in words: "1st of the month", "15th of the month", or "Last day of the month" when you chose the end of the month. It says "Choose your billing date" when no day is set yet.

## 3. Change it

1. Tap the picker and pick a date from tomorrow onwards. Today and past dates are not available.
2. The portal saves it at once and shows the day in words. Only the day of the month counts: pick the 15th of any month and your invoices fall due on the 15th of every month.
3. The 29th, 30th and 31st mean the **last day of the month**. Your invoices then fall due on the 28th, 29th, 30th or 31st, whichever is that month's last day. The 1st means the start of the month.

Invoices made from now on are due on this day. Invoices you already have keep their date, so a change never moves an unpaid invoice later.

<img src="../images/guides/billing-date-phone-light.webp" alt="Payments on a phone: the list of Pay Current Invoice, Transactions and Active Card, and below it the Billing date card with "15th of the month" in the date picker">

<img src="../images/guides/billing-date-picker-phone-light.webp" alt="The Billing date picker open on a phone, a calendar for December 2026 with the 15th highlighted">

## 4. When you cannot change it

The picker is disabled and a short note shows under it:

- No saved card: "Save a card first. Your card is charged on your billing date."
- An overdue invoice: "Pay your overdue invoice first, then change your billing date."
- You changed it recently: "You can change it again on …". The wait is **Billing day change interval (days)** in **Evergro Portal Settings**. It is 0 for now, which means no wait: you can change your day as often as you like. Choosing a day for the first time never waits.


## 5. For staff

On the **Customer** form in Desk, on the **Portal Users** tab under **Portal**, the field **Billing day** (1 to 28, or 31 for the last day of the month) sets the day, with no limits, and does not use up the customer's one change. When a subscription raises a new **Sales Invoice** for a customer with a billing day, the invoice's **Due Date** and its payment schedule are the next billing day on or after the posting date, whatever the **Days Until Due** of the subscription says. Subscriptions keep their own periods and invoice dates. Without a billing day nothing changes.

## 6. Related pages

- [Pay an invoice](pay-an-invoice.md)
- [API methods](../reference/api.md#get_billing_day)
