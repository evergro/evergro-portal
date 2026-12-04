---
title: Follow up open quotes
---
When a quote is still Open 1, 3 and 7 days after its date, the customer gets a friendly email with the quote PDF and a link to view and accept it online ([Send a quote link](send-a-quote-link.md)) and the call centre agent gets a ToDo to phone them. Staff set it up once.

## 1. Before you start

- The Company has **Phone No** and **WhatsApp number** filled. The emails print them.
- The default outgoing Email Account is the address replies should reach.
- The quotation has a **Contact Email**. Without one the customer gets no email, but the agent still gets the ToDo.

## 2. Who phones

Each ToDo goes to the person the Quotation is **assigned** to in Desk. When nobody is assigned, it goes to the agent who **made** the Quotation (its owner). Nothing to set up for that.

The setting **Quote follow-up agent** is only the fallback, for a quote that has neither, such as one made from the portal:

1. Open **Evergro Portal Settings** in Desk.
2. In **Quotes**, set **Quote follow-up agent** to the user who phones those customers.
3. Save.

<img src="../images/guides/portal-settings-desk-light.webp" alt="Evergro Portal Settings in Desk in four sections of two columns: Profile and properties, Payments, Referrals, and Lawns and quotes with Largest lawn 5000 and an empty Quote follow-up agent with its help text Gets a ToDo to phone the customer when a quote is still Open 3, 7 and 14 days after its date">

> **Warning:** With no assignee, no owner agent and no fallback agent, no ToDo is made and an Error Log called "Quote follow-up has no agent" appears on each day a quote is due. The emails still go out.

## 3. What happens

Every day Frappe checks the three Notifications **Quote Follow-up Day 1**, **Day 3** and **Day 7** (days 1, 3 and 7 since spec 035; they were 3, 7 and 14). A quote gets an email only while it is submitted, its status is Open and no subscription was made from it (its **Subscription** field is empty, see [Quote from a verified property](quote-from-a-verified-property.md)). Once it is Ordered, Lost or Expired it gets nothing more. The same day the portal's daily job adds a ToDo for the agent, once for each quote and day. Staff change the wording or switch a day off by editing its Notification: Desk > **Notification**, search for `Quote Follow-up`.

> **Note:** The three Notifications ship switched off (owner, 2026-12-04). Tick **Enabled** on each one you want to send. A migrate keeps your choice: the app updates the wording, days and condition of the three, and switches back on the ones that were on before it ran (spec 045).

<img src="../images/guides/quote-follow-up-notifications-desk-light.webp" alt="The Notification list in Desk filtered to Quote Follow-up, showing three enabled notifications sent Days After, with the subjects Your Evergro quote, Any questions about quote, and Your Evergro quote again">

The agent finds the calls in their **ToDo** list (Desk > **ToDo**, or the bell).

<img src="../images/guides/quote-follow-up-todo-desk-light.webp" alt="The ToDo list in Desk for e2e-staff@example.com with one open ToDo: Phone E2E Schedule Customer about quote SAL-QTN, Medium priority">

## 4. Related pages

- [Spec 020](../../specs/done/020-quote-follow-up.md)
- [Get help from the office](get-help.md)
