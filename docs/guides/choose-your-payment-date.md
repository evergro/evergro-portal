---
title: Choose your payment date
---
Every customer has one payment date: the day of the month their subscription invoices fall due and their saved card is charged. Staff can set it in Desk, and you can change it in the portal within a few limits.

To find it: **Account** > **Payments** (`/portal/account/payments`), the **Payment date** card under the list.

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).
- You have a saved card ([Update your card](update-your-card.md)), because the card is charged on your payment date.

## 2. See your payment date

Under the date picker the card says when your invoices fall due: "Your invoices fall due on the 25th of every month", "...on the last day of every month", or "...when each invoice is made" when no day is set yet.

## 3. Change it

1. Pick a date from tomorrow onwards. Today and past dates are not available.
2. The portal saves it at once. Only the day of the month counts: pick the 15th of any month and your invoices fall due on the 15th of every month.
3. The 29th, 30th and 31st mean the **last day of the month**. Your invoices then fall due on the 28th, 29th, 30th or 31st, whichever is that month's last day. The 1st means the start of the month.

Invoices made from now on are due on this day. Invoices you already have keep their date, so a change never moves an unpaid invoice later.

<img src="../images/guides/payment-date-phone-light.webp" alt="Payments on a phone: the list of Pay Current Invoice, Transactions and Active Card, and below it the Payment date card with a date picker and the line Your invoices fall due on the 25th of every month">

## 4. When you cannot change it

The date picker is disabled and the card shows the reason:

- No saved card: "Save a card first. Your card is charged on your payment date."
- An overdue invoice: "Pay your overdue invoice first, then change your payment date."
- You changed it recently: "You can change it again on …". The wait is **Billing day change interval (days)** in **Evergro Portal Settings** (30 by default). Choosing a day for the first time does not wait.

<img src="../images/guides/payment-date-changed-phone-light.webp" alt="The Payment date card on a phone after a change: Your invoices fall due on the 12th of every month and the reason You changed your payment date recently, with the date it can be changed again">

## 5. For staff

On the **Customer** form in Desk, the field **Billing day** (1 to 28, or 31 for the last day of the month) sets the day, with no limits, and does not use up the customer's one change. When a subscription raises a new **Sales Invoice** for a customer with a billing day, the invoice's **Due Date** and its payment schedule are the next billing day on or after the posting date, whatever the **Days Until Due** of the subscription says. Subscriptions keep their own periods and invoice dates. Without a billing day nothing changes.

## 6. Related pages

- [Pay an invoice](pay-an-invoice.md)
- [API methods](../reference/api.md#get_billing_day)
