---
title: Send a quote link
---
Every submitted quote has a secure link. The customer opens it on their phone without logging in, sees each line in plain words, adds any optional extras, and accepts or declines it. A monthly service quote then starts their subscription and emails them a portal login; any other quote becomes a Sales Order and they pay a deposit, or Pre-pay, with Paystack. A customer with a login also opens the same page inside the portal (`/portal/quotes/<quote number>`).

To find it: Desk > **Quotation**, and Desk > **Evergro Portal Settings** > **Lawns and quotes**.

## 1. Before you start

- **Evergro Portal Settings** > **Quote deposit percent** (50 by default): what a customer pays up front on a once-off quote. **Pre-pay discount percent** (5) and **Pre-pay minimum amount** (R5,000): a once-off quote above the minimum offers Pre-pay with that discount; 0 percent switches Pre-pay off. **Pre-pay days to pay** (7): how long a Pre-pay order may stay unpaid before it loses the discount; 0 never removes it.
- The quote's **Contact Email** is set, so the follow-up emails reach the customer.

## 2. Mark an extra as optional

In the quote's **Items**, open a line and tick **Optional**. The customer sees it under **Often bought together** with an **Add** button, and it is left out of the total until they add it. The PDF lists it under **Optional extras**, outside the total.

## 3. Submit

Save the quote and select **Submit**, whatever its amount.

Founder approval is switched off for now. To switch it on again: set **Evergro Portal Settings** > **Quote approval limit** to an amount, tick **Is Active** on the Workflow **Quotation approval**, and give the approver the **Founder** role (a System Manager may approve too). Quotes at or below the limit are then submitted from **Actions** > **Submit**; above it, **Actions** > **Request approval** and a Founder chooses **Approve**. A site installed after 2026-12-05 has no such Workflow yet: make it with `bench --site <site> execute portal.patches.make_quotation_approval_workflow.execute`.

## 4. What the customer gets

On submit the quote gets its link, valid until the quote's **Valid Till** date. The follow-up emails on days 1, 3 and 7 carry it (see [Follow up open quotes](follow-up-open-quotes.md)). To send the link yourself, open the submitted quote in Desk and choose **Evergro** > **Copy quote link**, then paste it into your message. You need a sales role (Sales User, Sales Manager or System Manager) and read access to the quote; a draft or cancelled quote has no button. After **Valid Till** the copied link no longer opens. A wrong, cut-off or expired link shows "This link is not valid" and nothing of the quote.

<img src="../images/guides/quote-copy-link-desk-light.webp" alt="A submitted quotation in Desk with the Evergro button group open, showing Copy quote link">

<img src="../images/guides/quote-link-phone-light.webp" alt="The quote page on a phone: a green block with the quote number, valid until date and Hi E2E Quote Customer, your quote is ready, then what is included, an extra with an Add button, and a bottom bar with the total, Accept and Not for me">

On a monthly plan quote the summary reads the plan's whole price as **Monthly**, which is the same amount as the plan button. **Once off** shows only when the quote has a real once-off add-on. Nothing is due today.

<img src="../images/guides/quote-summary-plan-phone-light.webp" alt="The Your quote card on a phone for a Standard weekly plan: five lines, Monthly R2 205,40, First payment R2 205,40, no Once off row, and Accept in the bottom bar">

<img src="../images/guides/quote-summary-plan-laptop-light.webp" alt="The quote page on a laptop with the Your quote card beside the lines, showing Monthly R2 205,40 and no Once off row">

A line whose item has before and after photos shows them under its text; staff add them as in [Add before and after photos to a service](add-before-and-after-photos.md).

Under the lines, short promises show. **To stop your plan, contact us** is among them on a monthly plan quote only: a once-off job has no plan to stop.

When a choice changes a total (adding an extra, choosing Pre-pay), the amount counts to its new value, green on the way up and red on the way down. Every total in the portal does this; with **reduce motion** switched on in the phone or computer it changes at once.

**Accept** asks how much to pay (**Pay a deposit**, or **Pre-pay** when it applies; under Pre-pay one line says the discount falls away if unpaid after **Pre-pay days to pay**, hidden when 0), and the customer's name. **Your name** is already filled in (the quote's contact, or inside the portal the person logged in) and can be changed. The terms open under **Read the terms**. **Download PDF** under the summary gives the quote PDF (print format **Quotation Plan**, also the default for Quotation and the format the Quote Sent and Quote Accepted emails attach). Its total is the page's total: the recommended plan and the lines every plan shares. The other plans are listed under **Other options** with what each costs a month, and optional extras under **Optional extras**, both marked as not in the total.

<img src="../images/guides/quote-pdf-light.webp" alt="The quote PDF: the lines of the recommended plan with a total of R 2 205.40, then Other options listing the other plans with what each costs a month, marked as not in the total">

A quote made with **Make maintenance quote** shows the plans first: Essential, Standard and Premium pills and a Weekly or Biweekly switch, opened on the plan you recommended. The total and the lines change as the customer picks; accepting starts the plan they picked.

<img src="../images/guides/quote-plan-choice-phone-light.webp" alt="The quote page on a phone with the Weekly and Biweekly switch, three plan pills Essential R1 740, Standard R2 241,20 marked Recommended and Premium R2 456 selected, the Premium lines below and a bottom bar with First payment R2 456,00 and Accept">

<img src="../images/guides/quote-plan-choice-laptop-light.webp" alt="The quote page on a laptop with the plan switch and pills on the left and the Your quote card with the first payment on the right">

<img src="../images/guides/quote-accept-phone-light.webp" alt="The accept sheet on a phone: Pay a deposit R3 000, Pre-pay R5 700 with Save R300 and the discount falls away if unpaid after 7 days, Your name filled in, Read the terms and Pay R3 000">

A customer with a login also gets the **Quote sent** notification and a **Your quote is ready** card on Home. The notification says **Accept it to start your plan** for a monthly plan and **Accept it to book the work** for a once-off quote. The card goes when the quote is accepted (a monthly one too), declined or expired, or when they press its cross.

<img src="../images/guides/quote-home-card-phone-light.webp" alt="Home on a phone with a Your quote is ready card showing the total, the valid until date, a cross and Review quote">

<img src="../images/guides/quote-portal-laptop-light.webp" alt="The same quote inside the portal on a laptop, with the side menu, the lines on the left and the summary with Accept quote and Not for me on the right">

## 5. When the customer accepts

- The quote gets a **Comment** with the name they typed, the time, the extras they ticked and which terms they saw.
- **A quote with a package line** (from [Quote from a verified property](quote-from-a-verified-property.md)) starts the subscription on the property's zone's next open day, sets the quote's **Subscription**, and emails the customer the portal invite, where they add their card. A once-off line on it becomes a Sales Order invoiced on the first visit day.
- **Pre-pay** puts the discount on the Sales Order (**Additional Discount Percentage**), sets **Pre-pay accepted on** and opens the checkout for the whole amount.
- **An unpaid Pre-pay order loses the discount.** When **Pre-pay days to pay** have fully passed after acceptance and nothing at all was paid, a daily job cancels the order and submits an amended one (its number ends in `-1`) at the quote's price, with a **Comment** on it and on the quote. The old payment link stops working. The customer then gets the **Pre-pay discount lapsed** notification and an email (Notification **Pre-pay Discount Lapsed**, once) with the quote link, which now says the discount lapsed and offers **Pay** for the whole full price of the new order, not a deposit. The link works for this payment even after **Valid Till**, and nothing else can be done with it; once paid, it expires like any other (the PDF is not offered after **Valid Till**). The email obeys the customer's **Invoices and payments** setting and needs an email address on the order or the Customer; the Comment says when none was sent, so contact them. A migrate switches the Notification back on if staff switched it off. The order is left alone when there is any sign of money (a Payment Entry or Journal Entry on it, an unallocated receipt from the customer since acceptance, money on a Paystack Payment Log, or money Paystack holds), when it is already invoiced or delivered, or when it is **On Hold** or **Closed**.
- **Any other quote** becomes a submitted **Sales Order** without the unticked extras, delivered after **First visit lead days**, and the quote is **Ordered**. The customer goes straight to the Paystack checkout for the deposit. If they leave it, opening the link again offers the payment until it is paid. The deposit is booked against the Sales Order.
- Once a quote is accepted, declined or expired, the extras that were not added no longer show; the ones that were added are listed under **What is included** and counted in the total. **Reopen quote** brings every extra back.
- A quote can be accepted once. The follow-up emails stop. The page shows **Accepted** at once, with no **Accept** or **Not for me** buttons, and offers only the payment still due.

<img src="../images/guides/quote-lapsed-phone-light.webp" alt="The quote page on a phone after the Pre-pay discount lapsed: an Accepted badge, Quote accepted, Your Pre-pay discount has lapsed, you can still pay the full price, and a Pay R6 000 button">

## 6. When the customer declines

**Not for me** asks for a reason first: **Confirm decline** or **Keep my quote**. The quote is set **Lost** with its **Quotation Lost Reason** (and the customer's note in **Detailed Reason**), and the follow-up emails stop. While it is still valid the customer can select **Reopen quote**, which sets it **Open** again.

<img src="../images/guides/quote-decline-phone-light.webp" alt="The decline sheet on a phone: five reasons, an optional note, Confirm decline and Keep my quote">
