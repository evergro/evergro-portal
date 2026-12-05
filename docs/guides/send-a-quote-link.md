---
title: Send a quote link
---
Every submitted quote has a secure link. The customer opens it on their phone without logging in, sees each line in plain words, adds any optional extras, and accepts or declines it. A monthly service quote then starts their subscription and emails them a portal login; any other quote becomes a Sales Order and they pay a deposit, or Pre-pay, with Paystack. A customer with a login also opens the same page inside the portal (`/portal/quotes/<quote number>`). A quote above R5,000 needs a Founder to approve it before it can be submitted.

To find it: Desk > **Quotation**, and Desk > **Evergro Portal Settings** > **Lawns and quotes**.

## 1. Before you start

- **Evergro Portal Settings** > **Quote deposit percent** (50 by default): what a customer pays up front on a once-off quote. **Quote approval limit** (R5,000 by default): above it a quote needs a Founder. **Pre-pay discount percent** (5) and **Pre-pay minimum amount** (R5,000): a once-off quote above the minimum offers Pre-pay with that discount; 0 percent switches Pre-pay off.
- Whoever approves big quotes has the **Founder** role (Desk > **User** > **Roles**). Until the owner names someone, a System Manager can approve too.
- The quote's **Contact Email** is set, so the follow-up emails reach the customer.

## 2. Mark an extra as optional

In the quote's **Items**, open a line and tick **Optional**. The customer sees it under **Often bought together** with an **Add** button, and it is left out of the total until they add it. The PDF still lists every line, so say in the description that it is an extra.

## 3. Submit, or ask for approval

Save the quote, then open **Actions**:

- At or below the limit: **Submit**. The quote is Approved and submitted.
- Above the limit: only **Request approval** is offered. The quote waits in **Pending approval**. A Founder opens it (Desk > **Quotation**, filter **Workflow State** = Pending approval) and chooses **Approve**, which submits it, or **Reject**, which sends it back to Draft. A submit that skips the approval is refused.

<img src="../images/guides/quotation-approval-desk-light.webp" alt="A draft quotation of R6,000 for E2E Quote Customer in Desk with the Actions menu open, offering only Request approval and Help">

## 4. What the customer gets

On submit the quote gets its link, valid until the quote's **Valid Till** date. The follow-up emails on days 1, 3 and 7 carry it (see [Follow up open quotes](follow-up-open-quotes.md)). To send it yourself, it is `/quote/<quote number>?key=<key>`: Desk > **Document Share Key**, filter **Reference Document Name** = the quote, gives the key. A wrong, cut-off or expired link shows "This link is not valid" and nothing of the quote.

<img src="../images/guides/quote-link-phone-light.webp" alt="The quote page on a phone: a green block with the quote number, valid until date and Hi E2E Quote Customer, your quote is ready, then what is included, an extra with an Add button, and a bottom bar with the total, Accept and Not for me">

**Accept** asks how much to pay (**Pay a deposit**, or **Pre-pay** when it applies), and the customer's name. The terms open under **Read the terms**. **Download PDF** under the summary gives the standard quote PDF.

<img src="../images/guides/quote-accept-phone-light.webp" alt="The accept sheet on a phone: Pay a deposit R3 000, Pre-pay R5 700 with Save R300, Your name, Read the terms and Pay R3 000">

A customer with a login also gets the **Quote sent** notification and a **Your quote is ready** card on Home. The card goes when the quote is accepted, declined or expired, or when they press its cross.

<img src="../images/guides/quote-home-card-phone-light.webp" alt="Home on a phone with a Your quote is ready card showing the total, the valid until date, a cross and Review quote">

<img src="../images/guides/quote-portal-laptop-light.webp" alt="The same quote inside the portal on a laptop, with the side menu, the lines on the left and the summary with Accept quote and Not for me on the right">

## 5. When the customer accepts

- The quote gets a **Comment** with the name they typed, the time, the extras they ticked and which terms they saw.
- **A quote with a package line** (from [Quote from a verified property](quote-from-a-verified-property.md)) starts the subscription on the property's zone's next open day, sets the quote's **Subscription**, and emails the customer the portal invite, where they add their card. A once-off line on it becomes a Sales Order invoiced on the first visit day.
- **Pre-pay** puts the discount on the Sales Order (**Additional Discount Percentage**) and opens the checkout for the whole amount. If the customer leaves without paying, the order still carries the discount, so check it before invoicing.
- **Any other quote** becomes a submitted **Sales Order** without the unticked extras, delivered after **First visit lead days**, and the quote is **Ordered**. The customer goes straight to the Paystack checkout for the deposit. If they leave it, opening the link again offers the payment until it is paid. The deposit is booked against the Sales Order.
- A quote can be accepted once. The follow-up emails stop.

## 6. When the customer declines

**Not for me** asks for a reason first: **Confirm decline** or **Keep my quote**. The quote is set **Lost** with its **Quotation Lost Reason** (and the customer's note in **Detailed Reason**), and the follow-up emails stop. While it is still valid the customer can select **Reopen quote**, which sets it **Open** again.

<img src="../images/guides/quote-decline-phone-light.webp" alt="The decline sheet on a phone: five reasons, an optional note, Confirm decline and Keep my quote">
