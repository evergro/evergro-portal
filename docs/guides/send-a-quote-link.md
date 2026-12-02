---
title: Send a quote link
---
Every submitted quote has a secure link. The customer opens it on their phone without logging in, sees each line in plain words, ticks any optional extras, types their name and taps **Accept quote**. A monthly service quote then starts their subscription and emails them a portal login; any other quote becomes a Sales Order and they pay a deposit with Paystack. A quote above R5,000 needs a Founder to approve it before it can be submitted.

To find it: Desk > **Quotation**, and Desk > **Evergro Portal Settings** > **Lawns and quotes**.

## 1. Before you start

- **Evergro Portal Settings** > **Quote deposit percent** (50 by default): what a customer pays up front on a once-off quote. **Quote approval limit** (R5,000 by default): above it a quote needs a Founder.
- Whoever approves big quotes has the **Founder** role (Desk > **User** > **Roles**). Until the owner names someone, a System Manager can approve too.
- The quote's **Contact Email** is set, so the follow-up emails reach the customer.

## 2. Mark an extra as optional

In the quote's **Items**, open a line and tick **Optional**. The customer sees it with a tick box, and it is left out of the total until they tick it. The PDF still lists every line, so say in the description that it is an extra.

## 3. Submit, or ask for approval

Save the quote, then open **Actions**:

- At or below the limit: **Submit**. The quote is Approved and submitted.
- Above the limit: only **Request approval** is offered. The quote waits in **Pending approval**. A Founder opens it (Desk > **Quotation**, filter **Workflow State** = Pending approval) and chooses **Approve**, which submits it, or **Reject**, which sends it back to Draft. A submit that skips the approval is refused.

<img src="../images/guides/quotation-approval-desk-light.webp" alt="A draft quotation of R6,000 for E2E Quote Customer in Desk with the Actions menu open, offering only Request approval and Help">

## 4. What the customer gets

On submit the quote gets its link, valid until the quote's **Valid Till** date. The follow-up emails on days 1, 3 and 7 carry it (see [Follow up open quotes](follow-up-open-quotes.md)). To send it yourself, it is `/quote/<quote number>?key=<key>`: Desk > **Document Share Key**, filter **Reference Document Name** = the quote, gives the key. A wrong, cut-off or expired link shows "This link is not valid" and nothing of the quote.

<img src="../images/guides/quote-link-phone-light.webp" alt="The quote link page on a phone: quote SAL-QTN-2026-00009 for E2E Quote Customer, valid until 1 January 2027, Clear the back garden R1 000, Extra 200 ticked and Extra 300 not, a total of R1 200, the terms, and the Accept quote form with the name Thandi Mokoena typed">

## 5. When the customer accepts

- The quote gets a **Comment** with the name they typed, the time, the extras they ticked and which terms they saw.
- **A quote with a package line** (from [Quote from a verified property](quote-from-a-verified-property.md)) starts the subscription on the property's zone's next open day, sets the quote's **Subscription**, and emails the customer the portal invite, where they add their card. A once-off line on it becomes a Sales Order invoiced on the first visit day.
- **Any other quote** becomes a submitted **Sales Order** without the unticked extras, delivered after **First visit lead days**, and the quote is **Ordered**. The customer goes straight to the Paystack checkout for the deposit. If they leave it, opening the link again offers **Pay the deposit** until it is paid. The deposit is booked against the Sales Order.
- A quote can be accepted once. The follow-up emails stop.
