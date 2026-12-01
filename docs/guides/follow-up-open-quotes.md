---
title: Follow up open quotes
---
When a quote is still Open 3, 7 and 14 days after its date, the customer gets a friendly email with the quote PDF and the call centre agent gets a ToDo to phone them. Staff set it up once.

## 1. Before you start

- The Company has **Phone No** and **WhatsApp number** filled. The emails print them.
- The default outgoing Email Account is the address replies should reach.
- The quotation has a **Contact Email**. Without one the customer gets no email, but the agent still gets the ToDo.

## 2. Choose the agent

1. Open **Evergro Portal Settings** in Desk.
2. In **Quotes**, set **Quote follow-up agent** to the user who phones customers.
3. Save.

> **Warning:** With no agent set, no ToDo is made and an Error Log called "Quote follow-up has no agent" appears on each day a quote is due. The emails still go out.

## 3. What happens

Every day Frappe checks the three Notifications **Quote Follow-up Day 3**, **Day 7** and **Day 14**. A quote gets an email only while it is submitted and its status is Open. Once it is Ordered, Lost or Expired it gets nothing more. The same day the portal's daily job adds a ToDo for the agent, once for each quote and day. Staff change the wording or switch a day off by editing its Notification.

## 4. Related pages

- [Spec 020](../../specs/020-quote-follow-up.md)
- [Get help from the office](get-help.md)
