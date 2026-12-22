---
title: Pause, change or cancel your plan
---
A customer can pause a plan, change its package or how often we visit, or cancel it, without phoning the office. Each action asks for a clear confirmation and then sends a message by in-app notification, email and WhatsApp (each is off until the owner switches it on, see [Messages catalogue](messages-catalogue.md)).

To find it: **Account** > **My properties**, then the property. **Pause** and **Change plan** sit side by side inside the property's **Your plan** card, and **Cancel plan** is a quiet red link under a line below them so it is never tapped by mistake, with a banner when the plan is paused, ending or waiting to change. The address of each action keeps the place on a refresh: `/portal/account/properties/<property>/pause`, `/change` and `/cancel`. A property with no plan sends the customer back to the property. The old `/portal/account/plan` addresses (and the links in older messages) redirect to the plan's property.

## 1. Pause

1. Select **Pause** and pick 1, 2 or 3 months (the longest is the setting `pause_maximum_months`) and so the return date.
2. Read the confirmation: visits stop when the month you have paid for ends, start again on the date shown, and you pay a flat fee for each paused month (`pause_fee_per_month`, R100), taken from your card on your usual billing day. The invoice of a paused month holds only that fee line.
3. Select **Confirm the pause**.

Rules the server checks: one pause in 12 months (`pause_maximum_per_year`)and no pause on a plan that is ending. There is no cap on how many plans are paused. A choice that breaks a rule is greyed out with the reason. Seven days before the restart (`pause_reminder_days`) the customer gets a reminder, and **Confirm restart** on the property's plan card records that they confirmed. The plan restarts on that date either way.

<img src="../images/guides/plan-pause-confirm-phone-light.webp" alt="Pause my plan on a phone: Pause for 2 months, with the dates visits stop and start again, the R100 a month fee, and the Confirm the pause and Choose again buttons">

Changing your mind (`plan_pause.cancel_pause`, `plan_pause.resume_early`):

- **Cancel the pause** shows while the pause has not started. It clears the pause, gives back the visits the pause skipped, and does not count as the year's pause.
- **Restart on <date>** shows once the pause is running. It ends the pause at the first day not yet billed, so no pause fee is taken for the months after it. The visits the pause skipped from that day come back. It does count as the year's pause.
- Both send the customer a **Plan Resumed** message (in-app and email, standard security line).

<img src="../images/guides/plan-paused-phone-light.webp" alt="Property details on a phone: the Your plan card with the plan name, Active, and a green box saying Paused from 23 December until 23 February 2027, with a Cancel the pause button, and Pause greyed out">

<img src="../images/guides/plan-paused-laptop-light.webp" alt="Property details on a laptop: the Your plan card with the paused box, the Cancel the pause button, Pause greyed out beside Change plan, and a red Cancel plan link">

## 2. Change plan

1. Select **Change plan** and pick a package. The choices are grouped by how often we visit (every week, every 2 weeks) and each shows the price a month. The current plan is marked **Your plan now** and cannot be picked.
2. Read the confirmation: the price now beside the new price, the visits and the start date, which is the next billing period. Nothing changes before then.
3. Select **Confirm the change**.

The new plan waits on the Subscription (`custom_pending_change`). The daily job `plan_change.apply_due_changes` writes it in the day before the period starts, so the invoice and the visits both follow the new plan from the first day. Visits already made from that day on are marked Skipped, never deleted, and the new plan makes its own. Add-ons stay as they are.

<img src="../images/guides/plan-change-phone-light.webp" alt="Change my plan on a phone: packages grouped under Every week and Every 2 weeks, each with its price a month, and the current plan marked Your plan now">

<img src="../images/guides/plan-change-confirm-phone-light.webp" alt="Confirm a plan change on a phone: the price now beside the new price, the visits and start date, and the Confirm the change button">

<img src="../images/guides/plan-change-laptop-light.webp" alt="Change my plan on a laptop: three package cards for each frequency with the current plan marked">

## 3. Cancel

1. Select **Cancel plan**. If a pause is possible, **Need a break instead?** comes first, then what happens if you cancel.
2. Pick a reason (the list is `cancellation_reasons` in Evergro Portal Settings; the answer is saved as a Comment on the Subscription). **Cancel my plan** stays off until you do. **Keep my plan** is the main button.
3. Select the red **Cancel my plan** and confirm in the pop-up.

Visits continue to the end of the month already paid, and there is no refund. The screen shows the last bill date. The Subscription is set to `cancel_at_period_end`; ERPNext ends it at the end of that period and no new invoice is made. Visits already made after that date are marked Skipped. The confirmation uses the long (sensitive) security line.

<img src="../images/guides/plan-cancel-phone-light.webp" alt="Cancel my plan on a phone: a pause offer, what happens if you cancel, reasons to pick from, then Keep my plan and a red Cancel my plan button">

<img src="../images/guides/plan-cancel-reason-laptop-light.webp" alt="Cancel my plan on a laptop with a reason picked, Keep my plan as the main button and the red Cancel my plan button below it">

<img src="../images/guides/plan-laptop-light.webp" alt="Property details on a laptop: the Your plan card with the plan name, Active, the Pause and Change plan buttons side by side and a red Cancel plan link below a line">

## 4. Crediting a missed visit

There is no automatic credit. When we miss a paid visit, staff credit the customer by hand: open the customer's Sales Invoice, select **Create > Return / Credit Note**, set the amount, and submit. The next invoice shows the credit.

## 5. Related

- [Choose your billing date](choose-your-payment-date.md)
- [Messages catalogue](messages-catalogue.md)

The customer portal has no dark theme, so these screens have a light picture only.
