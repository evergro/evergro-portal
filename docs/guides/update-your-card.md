---
title: Update your card
---
**Active card** shows the one card Evergro charges for your invoices. Add a card, or replace it, with a small card check that proves the card works.

To find it: **Account** > **Payments** > **Active card** (`/portal/account/payments/card`).

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).
- Staff have set **Card check amount** in **Evergro Portal Settings** (R1 by default).
- The Paystack accounts point to a ledger account, not a group account. See the note in section 4.

## 2. See your card

The card shows its brand, the last four digits and the expiry date. Paystack does not send the name on the card, so no name is shown. With no card yet you see **No card yet** and **Add card**.

<img src="../images/guides/card-phone-light.webp" alt="Active card on a phone: a green card with VISA, •••• •••• •••• 4242 and Expires 08/30, and an Update card button">

## 3. Update or add the card

1. Select **Update card** (or **Add card**).
2. Read **A quick card check** and select **Continue**.
3. The card check opens: one line, **Card check**, for the card check amount. Select **Pay R …**.
4. Enter the new card in Paystack's window and confirm.

<img src="../images/guides/card-check-notice-phone-light.webp" alt="Pay R1 to change your card on a phone, under the title Active card: R1, the line We save a card by charging R1 to it. The R1 comes off your next invoice, three steps naming Paystack's Pay R 1.00 button, and a Pay R1 to change your card button">

<img src="../images/guides/card-check-phone-light.webp" alt="The card check page on a phone: Check your new card, Your card check with one line Card check for R 1.00 and the note that it comes off your next invoice, Your details, Add a new card with the note about Paystack's secure window, the tick box I authorise Evergro to charge this card automatically for my subscription invoices on their due date, and for any invoice or order that becomes overdue, until I remove the card or cancel, and Pay R 1.00">

You must tick the box before **Pay R 1.00** works. By ticking it you authorise Evergro to charge the card automatically for your subscription invoices on their due date and for any invoice or order that becomes overdue, until you remove the card or cancel. Without the tick the card is not saved. The page is `frappe_paystack`'s, so the words are the same on a pay link ([frappe_paystack spec 007](../../../frappe_paystack/specs/007-charge-overdue-with-consent.md)).

## 4. What happens next

You see **Card updated**. The new card is now your one card: it is saved as the default and any other card is switched off. A declined card changes nothing, and your old card stays.

<img src="../images/guides/card-updated-phone-light.webp" alt="Card updated on a phone with a green tick, Your new card is ready for future payments. The R1 comes off your next invoice, and a Done button">

The amount is not refunded. It is booked as money received from you for no invoice yet (an unallocated advance **Payment Entry**), and your next invoice takes it off, because every new **Sales Invoice** has **Allocate Advances Automatically** ticked.

> **Warning:** Staff: the card check is booked to the account of the Paystack **Payment Gateway Account** (else the **Suspense Account** of **Paystack Gateway Setting**). If that is a group account, the booking fails with "… is a Group Account and group accounts cannot be used in transactions" on the **Paystack Payment Log**, the card is still saved, and the R1 is not credited until the account is fixed.

## 5. Related pages

- [Pay an invoice](pay-an-invoice.md)
- [API methods](../reference/api.md#start_card_update)
