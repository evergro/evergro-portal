---
title: See and download your invoices
---
**Transactions** lists every invoice Evergro sent you and every payment you made, newest first. Download any invoice as a PDF, or open an unpaid one to pay it.

To find it: **Account** > **Payments** > **Transactions** (`/portal/account/payments/transactions`).

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. See your invoices and payments

Each row shows the number, **Invoice** or **Payment**, the date, the amount and a status:

| Status | What it means |
| :--- | :--- |
| **Paid** | Nothing is left to pay. Payments are always **Paid** |
| **Due** | Not paid yet, and the due date has not passed |
| **Overdue** | Not paid, and the due date has passed |

Cancelled invoices, draft invoices and credit notes are not listed.

<img src="../images/guides/transactions-phone-light.webp" alt="Transactions on a phone: invoice ACC-SINV-2026-00320 for R 800.00 marked Due with an arrow and a download icon, then other due invoices, a payment and a paid invoice, each number on one line with the amount under it">

<img src="../images/guides/transactions-laptop-light.webp" alt="Transactions on a laptop: one card listing due invoices, a payment and a paid invoice, with the amount and status on the right and a download icon at the end of each invoice row">

## 3. Download an invoice

1. Select the download icon at the end of the invoice's row.

Your browser saves the invoice as a PDF named after it, like `ACC-SINV-2026-00033.pdf`. Payments have no download.

> **Note:** The PDF uses the default print format for **Sales Invoice**. Staff change it in Desk with **Customize Form** > **Sales Invoice** > **Default Print Format**. With none set, Frappe's standard layout is used.

## 4. Pay an unpaid invoice

Select a **Due** or **Overdue** row. It opens the checkout for that invoice. See [Pay an invoice](pay-an-invoice.md).

## 5. Related pages

- [Pay an invoice](pay-an-invoice.md)
- [API methods](../reference/api.md#get_transactions)
