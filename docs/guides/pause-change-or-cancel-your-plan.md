---
title: Pause, change or cancel your plan
---
A customer can pause a plan, change its package or how often we visit, or cancel it, without phoning the office. Each action asks for a clear confirmation and then sends a message by in-app notification, email and WhatsApp (each is off until the owner switches it on, see [Messages catalogue](messages-catalogue.md)).

To find it: **Account** > **My plan** (`/portal/account/plan`). The address of each action keeps the place on a refresh: `/portal/account/plan/pause?plan=<subscription>`, `/change` and `/cancel`.

## 1. Pause

1. Select **Pause** and pick 1, 2 or 3 months (the limits are settings: `pause_minimum_months`, `pause_maximum_months`).
2. Read the confirmation: visits stop when the month you have paid for ends, start again on the date shown, and you pay a flat fee for each paused month (`pause_fee_per_month`, R100), taken from your card on your usual billing day. The invoice of a paused month holds only that fee line.
3. Select **Confirm the pause**.

Rules the server checks: one pause in 12 months (`pause_maximum_per_year`), never overlapping the winter rest, and no more than `pause_maximum_share_percent` of running plans paused in any one month. A choice that breaks a rule is greyed out with the reason. Seven days before the restart (`pause_reminder_days`) the customer gets a reminder, and **Confirm restart** on the plan page records that they confirmed. The plan restarts on that date either way.

<img src="../images/guides/plan-pause-confirm-phone-light.webp" alt="Pause my plan on a phone: Pause for 2 months, with the dates visits stop and start again, the R100 a month fee, and the Confirm the pause and Choose again buttons">

Changing your mind (`plan_pause.cancel_pause`, `plan_pause.resume_early`):

- **Cancel the pause** shows while the pause has not started. It clears the pause, gives back the visits the pause skipped, and does not count as the year's pause.
- **Restart on <date>** shows once the pause is running. It ends the pause at the first day not yet billed, so no pause fee is taken for the months after it. The visits the pause skipped from that day come back. It does count as the year's pause.
- Both send the customer a **Plan Resumed** message (in-app, email and WhatsApp `plan_resumed`, standard security line).

<img src="../images/guides/plan-paused-phone-light.webp" alt="My plan on a phone: the property, the monthly price and a green box saying Paused from 23 December until 23 February 2027, with a Cancel the pause button, and Pause greyed out">

<img src="../images/guides/plan-paused-laptop-light.webp" alt="My plan on a laptop: the same card with the paused box, the Cancel the pause button and the Pause, Change plan and Cancel buttons">

## 2. Change plan

1. Select **Change plan** and pick a package and frequency. Each choice shows the price a month and the visits a month.
2. Read the confirmation: the new price, the visits and the start date, which is the next billing period. Nothing changes before then.
3. Select **Confirm the change**.

The new plan waits on the Subscription (`custom_pending_change`). The daily job `plan_change.apply_due_changes` writes it in the day before the period starts, so the invoice and the visits both follow the new plan from the first day. Visits already made from that day on are marked Skipped, never deleted, and the new plan makes its own. Add-ons stay as they are.

<img src="../images/guides/plan-change-phone-light.webp" alt="Change my plan on a phone: the packages weekly and every two weeks, each with its price a month and visits a month, and the current plan marked">

## 3. Cancel

1. Select **Cancel**. If a pause is possible, **Need a break instead?** comes first.
2. Pick a reason (the list is `cancellation_reasons` in Evergro Portal Settings; the answer is saved as a Comment on the Subscription).
3. Select **Cancel my plan** and confirm.

Visits continue to the end of the month already paid, and there is no refund. The screen shows the last bill date. The Subscription is set to `cancel_at_period_end`; ERPNext ends it at the end of that period and no new invoice is made. Visits already made after that date are marked Skipped. The confirmation uses the long (sensitive) security line.

<img src="../images/guides/plan-cancel-phone-light.webp" alt="Cancel my plan on a phone: the date visits continue until, and a list of reasons to pick from with the Cancel my plan button below">

<img src="../images/guides/plan-laptop-light.webp" alt="My plan on a laptop: one card with the property, the monthly price and the Pause, Change plan and Cancel buttons">

## 4. The visit guarantee and the winter rest

- A paid week outside the winter rest with no completed visit is credited off the next invoice: the monthly price divided by that month's visits, rounded as `visit_credit_rounding` says, added to the invoice's discount. The daily job `visit_credit.raise_credits` is safe to run twice, and the customer gets a **Visit Credit** message. Weeks the customer skipped, paused or inside a closure get none.
- The **Winter rest dates** table in Evergro Portal Settings stops the visit generator, and the daily job marks visits already inside it Skipped.
- **Mark day rained off** on a Route Zone moves that day's visits to the zone's **Catch-up day** (Friday or Saturday) in the same week, else the next open day outside any closure, and tells each customer the new date.

## 5. Related

- [Choose your billing date](choose-your-payment-date.md)
- [Messages catalogue](messages-catalogue.md)
- A week outside the winter rest in which no visit was made at all (the generator failed, so there is no visit to credit) gets a ToDo for staff on the Subscription, from the daily job `missing_visits.check_for_missing_visits`. There is one ToDo for each plan and week, even after staff close it. Make the visit or credit the week by hand.
- The first `catch_up_round_count` weeks (rounds) after a closure give each stop `catch_up_extra_minutes_per_stop` more minutes in its budgeted hours, because the grass is long. Both are in Evergro Portal Settings > Visits and schedule. The extra time is added when the visit is made, so staff see it on the visit's budgeted hours. With 0 minutes nothing changes.
- Every new subscription invoice says how many visits its billing period holds and how many were delivered this year, in the description of its first line (every print format and the portal show it; the invoice's remarks do not print). A period inside the winter rest reads "No visits this billing period, because of our winter rest. Your monthly price stays the same." A paused month gets no count. The count comes from the same days the visit generator uses (`invoice_visits.add_visit_count`), so it is right even when the visits are not made yet.

## 5. Also tell someone about visits

On **My plan**, **Also tell someone about visits** adds one extra person (a name and a mobile number) who gets the visit messages by WhatsApp: the day before, moved, skipped, rained off and done (`plan_contact.VISIT_KINDS`). Nothing about money, the account or offers goes to them, and the review ask stays with the customer.

- The customer must tick that the person agreed. Without the tick, or without a mobile number we can send to, nothing is saved and nothing is sent.
- The person is greeted by their own name. The messages still obey the customer's own WhatsApp switch for that kind of message, and the quiet hours, and the master switch: while WhatsApp is off, a dry run is written for each.
- The portal link in a visit message needs the customer's login, so it is of little use to the other person. A later change can leave it out for them.
- Staff can edit the three fields on the Subscription in Desk (`custom_also_notify_name`, `custom_also_notify_phone`, `custom_also_notify_agreed`).

<img src="../images/guides/plan-also-notify-form-phone-light.webp" alt="My plan on a phone with the also-tell form open: their name, their mobile number, a ticked box saying they know and are happy to get these messages, and Save and Close buttons">

<img src="../images/guides/plan-also-notify-saved-laptop-light.webp" alt="My plan on a laptop after saving: the line Visit messages also go to Thandi Dlamini, and a Change who we also tell button">
