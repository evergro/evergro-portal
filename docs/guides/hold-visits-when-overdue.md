---
title: Hold visits when an invoice is overdue
---
frappe_paystack tags a customer **Service Paused** when an invoice is overdue by its **Service Pause Days** (14 by default, on the Paystack Gateway Setting). The portal can then hold that customer's visits. It is off until you turn it on.

## 1. See who would be held

Open the report **Visits on hold** (search for it in Desk). It lists every customer with the tag: since when, what is overdue, how many visits are coming and which is next. It works while the hold is off, so read it before you turn the hold on.

## 2. Turn it on

In **Evergro Portal Settings**, on the **Visits and schedule** tab, tick **Hold visits when an invoice is overdue** and save.

## 3. What happens

- The customer's Upcoming visits of today and later are not in the Service Visit list or in Report Builder. The crew does not work them. A visit still opens by its name (from a link or a reminder), and the form says **On hold** at the top. **Visits to close** still lists a held visit of today, marked **On hold**.
- No **visit tomorrow** reminder is sent, and no message that new visits are booked.
- The portal shows **On hold** with **Pay now**. The customer cannot skip or move a held visit.
- All the customer's properties are held, because the tag is on the customer.
- Visits are still made by the daily job, and are held like the others.

## 4. When it ends

A payment against an invoice ends the hold within a minute or so, when nothing is overdue by the pause days any more. Money booked in another way, such as a Journal Entry or a credit note, ends it at the next daily run.

Removing the tag by hand releases the visits at once. The daily run adds it again if an invoice is still overdue. Adding it by hand holds the visits, and the daily run removes it if nothing is overdue.

## 5. Visits whose day passed

A held visit is not moved, skipped or credited by itself. It stays **Upcoming** and gets a comment **On hold** that night. Decide what to do with it: reschedule it, mark it Skipped with a reason, or leave it. The report counts them under **Days passed on hold**.

## 6. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| A tagged customer's visits are still listed | The switch is off | Turn it on (section 2) |
| The customer paid and is still held | Something else is still overdue, or the payment was not booked against an invoice | Open the report and the customer's invoices |
