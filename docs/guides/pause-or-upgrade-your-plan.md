---
title: Pause or upgrade your plan
---
A customer can pause a plan, or upgrade a yard maintenance plan to a higher one, without phoning the office. There is no cancel and no downgrade in the portal: the plan card ends with one line, "To stop your plan, call or WhatsApp us", and the words **call** and **WhatsApp** are links to the numbers staff keep on the default Company (the same numbers as the **Support** tab). Pause and Upgrade send a message by in-app notification, email and WhatsApp (each is off until the owner switches it on, see [Messages catalogue](messages-catalogue.md)).

To find it: **Account** > **My properties**, then the property. **Pause** and **Upgrade** sit side by side inside the property's **Your plan** card, with a banner when the plan is paused, ending or waiting to change. A plan that is not yard maintenance (an add-on, a plan staff made by hand) shows **Pause** alone. Pause has its own address that keeps the place on a refresh: `/portal/account/properties/<property>/pause`. A property with no plan sends the customer back to the property. The old `/portal/account/plan` addresses (and the links in older messages) redirect to the plan's property.

## 1. Pause

1. Select **Pause** and pick 1, 2 or 3 months (the longest is the setting `pause_maximum_months`) and so the return date.
2. Read the confirmation: visits stop when the month you have paid for ends, start again on the date shown, and you pay a flat fee for each paused month (`pause_fee_per_month`, R100), taken from your card on your usual billing day. The invoice of a paused month holds only that fee line.
3. Select **Confirm the pause**.

Rules the server checks: one pause in 12 months (`pause_maximum_per_year`)and no pause on a plan that is ending. There is no cap on how many plans are paused. A choice that breaks a rule is greyed out with the reason. Seven days before the restart (`pause_reminder_days`) the customer gets a reminder, and **Confirm restart** on the property's plan card records that they confirmed. The plan restarts on that date either way.

<img src="../images/guides/plan-pause-confirm-phone-light.webp" alt="Pause my plan on a phone: Pause for 2 months, with the dates visits stop and start again, the R100 a month fee, and the Confirm the pause and Choose again buttons">

Changing your mind (`plan_pause.cancel_pause`, `plan_pause.resume_early`):

- **Cancel the pause** shows while the pause has not started. It clears the pause, sets the visits the pause skipped back to Upcoming (no second visit is made), and does not count as the year's pause.
- **Restart on <date>** shows once the pause is running. It ends the pause at the first day not yet billed, so no pause fee is taken for the months after it. The visits the pause skipped from that day come back. It does count as the year's pause.
- Both send the customer a **Plan Resumed** message (in-app and email, standard security line).

<img src="../images/guides/plan-paused-phone-light.webp" alt="Property details on a phone: the Your plan card with the plan name, Active, and a green box saying Paused from 23 December until 23 February 2027, with a Cancel the pause button, and Pause greyed out">

<img src="../images/guides/plan-paused-laptop-light.webp" alt="Property details on a laptop: the Your plan card with the paused box, the Cancel the pause button, Pause greyed out and the line To stop your plan, call or WhatsApp us">

## 2. Upgrade

Only a yard maintenance plan (a package line) is offered **Upgrade**, and only while the plan is running, not ending, not paused, has no change waiting, the lawn drawing is checked by staff and there is a plan that costs more a month. The top plan (Premium every week) never sees it.

1. Select **Upgrade**. The server makes a quote of the property (or reuses the open one) that offers only the plans costing more a month than today's package, at both frequencies, and opens its page: `/quote/<name>?key=<key>` (spec 035). The cheapest higher plan at the current frequency is picked first.
2. The customer picks a plan with the plan pills on the quote page, types their name and accepts. There is no deposit.
3. The new plan waits on the Subscription (`custom_pending_change`) and starts with the next billing period. The daily job `plan_change.apply_due_changes` writes it in the day before the period starts, so the invoice and the visits both follow the new plan from the first day. Visits already made from that day on are marked Skipped, never deleted, and the new plan makes its own. Add-ons stay as they are. The customer gets the **Plan Changed** message.

Accepting a quote that has a package line for a property that already has a running plan changes that plan. It never starts a second Subscription. The quote's price is the same server pricing as the offer page. The portal's own Quote Sent notification is not sent for an upgrade quote, because the customer just asked for it.

Customers who want less (a downgrade) call or WhatsApp us, and staff change the plan in Desk.

When a customer asks to stop, staff open the Subscription in Desk and choose **Actions > Cancel Subscription**. The dialog has one choice, **Skip all upcoming visits now**, off by default. Off: the visits up to the end of the month the customer has paid for still happen, and every visit after it is skipped with the reason "Plan ended". On: every upcoming visit is skipped today. Visits that are done, in progress, already skipped or moved are never changed, and the visit generator makes no more. The customer gets one message, not one for each visit.

<img src="../images/guides/plan-upgrade-quote-phone-light.webp" alt="The upgrade quote on a phone: the plan pills show only the plans that cost more than the current one, with the price a month for each and the Accept button below">

<img src="../images/guides/plan-laptop-light.webp" alt="Property details on a laptop: the Your plan card with the plan name, Active, the Pause and Upgrade buttons side by side and the line To stop your plan, call or WhatsApp us">

## 3. Stopping a plan

The customer calls or WhatsApps us. Staff end the plan in Desk with the Subscription's own **Cancel** (`cancel_at_period_end`): ERPNext ends it at the end of the paid month, no new invoice is made and the visit generator makes no visit after that date. Visits already made after that date are not skipped by the system: skip them by hand on the Service Visit list.

## 4. Crediting a missed visit

There is no automatic credit. When we miss a paid visit, staff credit the customer by hand: open the customer's Sales Invoice, select **Create > Return / Credit Note**, set the amount, and submit. The next invoice shows the credit.

## 5. Related

- [Choose your billing date](choose-your-payment-date.md)
- [Messages catalogue](messages-catalogue.md)

The customer portal has no dark theme, so these screens have a light picture only.
