---
title: Pay an invoice
---
Pay any unpaid invoice from the portal: with your saved card in one tap, or with a new card in Paystack's secure window. You can fix your email, mobile and billing address on the way.

To find it: **Account** > **Payments** > **Pay current invoice**, or select a **Due** or **Overdue** invoice in **Transactions**. The URL is `/portal/account/payments/checkout?invoice=<invoice number>`.

## 1. Before you start

- Your login is linked to a customer, and that customer has an unpaid invoice.
- Paystack is set up for the company in **Paystack Gateway Setting**.

Business customers who pay by EFT (a commercial customer group with no saved card) see no **Pay current invoice**, **Active card** or **Billing date** on **Payments**, and invoices in **Transactions** open no checkout. They download each invoice and pay it by EFT.

**Pay current invoice** opens your oldest unpaid invoice. With nothing to pay it says **Nothing to pay**.

An invoice that nobody paid by its third reminder is cancelled and replaced by an amended invoice with the late fee as its own line, for example `ACC-SINV-2026-00262-1`. The old link (`?invoice=ACC-SINV-2026-00262`), an old notification and an old email still work: they open the newest invoice, with the fee.

<img src="../images/guides/checkout-late-fee-phone-light.webp" alt="The checkout on a phone for an amended invoice: ACC-SINV-2026-00269-1 with Test Monthly Lawn Care R 800.00, a separate Late Fee line of R 80.00 and Total due today R 880.00">

## 2. Check what you are paying

The checkout shows the invoice number and date, each line with its amount, and **Total due today**: the whole amount still owed. Part payments are not possible.

<img src="../images/guides/checkout-laptop-light.webp" alt="The checkout on a laptop inside the portal: Your service with the invoice line and Total due today R 800.00 on the left; Your details, and Payment method with the saved Visa ending 4242 selected, Add a new card, the authorisation line and Pay R 800.00 on the right">

## 3. Pay with your saved card

Your saved card is listed first and already selected.

1. Check the card ending, like **•••• 4242**.
2. Select **Pay R …**.

No Paystack window opens. The card is charged and you see **Payment received**.

<img src="../images/guides/checkout-phone-light.webp" alt="The checkout on a phone: Your service for R 800.00, Your details with name, email, mobile and billing address and an Edit link, then Payment method with the saved Visa ending 4242 selected and the Pay R 800.00 button">

## 4. Pay with a new card

1. Select **Add a new card**. The page says "You'll enter your card in Paystack's secure window." It never asks for card numbers itself.
2. Tick **Save my card details for future payments** if you want to.
3. Select **Pay R …**. Paystack's window fills the screen.
4. Enter your card in Paystack's window and confirm.

When Paystack accepts the card you see **Payment received**. When it refuses, the window closes and the reason shows above the **Pay** button, like **Card declined.** Nothing was charged, so try again or use another card.

<img src="../images/guides/checkout-new-card-phone-light.webp" alt="Payment method on a phone with Add a new card selected, the note You'll enter your card in Paystack's secure window, and the Save my card details for future payments box">

### The first invoice of a new plan

A plan's first invoice can also hold once-off work, like a garden cleanup, so there is one invoice to pay. The checkout then tags each line **Monthly** or **Once-off**, shows **Total due today** for the whole invoice, and under it **Then R… a month until you cancel**: what the plan costs each month after this one, less any discount on the plan. The box you tick names both amounts. The button says **Subscribe**, and the card is always saved for the monthly payment.

<img src="../images/guides/checkout-subscription-phone-light.webp" alt="The checkout on a phone for a plan's first invoice: Weekly Lawn Care R 800.00 tagged Monthly, Garden Cleanup R 1500.00 tagged Once-off, Total due today R 2,300.00 with Then R 800.00 a month until you cancel, and the consent box saying R 2 300.00 now, then R 800.00 a month">

> **Note:** Staff: make the plan's first invoice from the **Subscription**, keep it as a draft, add the once-off items, then submit it. The monthly amount comes from the Subscription's plans, not from the invoice.

## 5. Fix your details

Your details are where the receipt goes and who we contact about the invoice.

1. Select **Edit** on **Your details**.
2. Change the **Email**, **Mobile number**, **Billing address**, **City** or **Postal code**.
3. Select **Save details**. **Cancel** closes the form without saving.

The card shows the new details at once, and they are kept for your next invoice. Your name cannot be changed here: contact us. A wrong email shows **Enter a valid email address.**, and an empty street or city shows **Enter your street address and city.**

<img src="../images/guides/checkout-details-phone-light.webp" alt="Your details open for editing on a phone: Email, Mobile number, Billing address, City and Postal code fields with Cancel and Save details buttons">

> **Note:** These are the details on your account for invoices and receipts. The phone number on **Your profile** is your login's own number and does not change. When your billing address is also your garden's address, a new billing address is added, so the crew's address never moves.

## 6. What happens next

You see **Payment received** with the invoice number. The invoice shows **Paid** in **Transactions** once Paystack confirms the payment to Evergro through its webhook, which books the payment in ERPNext.

<img src="../images/guides/checkout-paid-phone-light.webp" alt="Payment received on a phone: a tick, Thank you., We'll email your receipt for ACC-SINV-2026-00033 shortly, and a Back to transactions button">

A paid invoice cannot be opened for payment again: it says **This invoice is already paid. Thank you.**

## 7. Related pages

- [See and download your invoices](see-and-download-your-invoices.md)
- [API methods](../reference/api.md#start_invoice_payment)
