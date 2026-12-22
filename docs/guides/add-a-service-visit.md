---
title: Add a service visit
---
A **Service Visit** is one trip to a customer's property. Customers see it under **Schedule** in the portal. Staff also use it to see whether a visit earned its time: it budgets the man-hours from what the customer pays, splits them across the crew, and compares them with the hours worked.

To find it: Desk (`/app`) > **Service Visit** > **Add Service Visit**.

## 1. Before you start

- The customer exists and has an **Address** for the property.
- For the budget, set these once:
  - **Target rate per man-hour** on the service's **Item** (for example R200), or **Default target rate per man-hour** on the default **Company** for every service without its own.
  - **Visits per month** on the **Subscription Plan** (for example 4 for weekly). The plan must bill every month.
- The crew are **Employee** records.
- For **Rate us**, the default **Company** has the **Google review link** (for Evergro `https://g.page/r/CfVHT0_brpCKEBM/review`). A customer sees **Rate us on Google** after each completed visit. Leave it blank to hide it.

## 2. Add the visit

1. Select the **Customer** and the **Property** (their address).
2. Select the **Subscription** the visit belongs to. **Service** fills itself in when the subscription sells a package, or one service with or without add-ons (items in **Offer Add-ons**). The budget of a service with add-ons counts the service only. With two or more services, pick one.
3. Set the **Scheduled date**. It is fixed once you save: to move a visit later, use **Reschedule** (section 4).
4. Check the **Window start** and **Window end** the customer sees. Left blank, they are filled from the property's [Route Zone](set-up-route-zones.md) when you save.
5. Leave **Status** at **Upcoming**.
6. On the **Crew and budget** tab, add a row for each **Employee** on the visit.
7. Select **Save**. When the visit has a subscription, **Tasks** fill themselves in from its plan (see Tasks come from the plan).

The budget fields fill in when you save:

| Field | How it is worked out | Example |
| :--- | :--- | :--- |
| **Visit revenue** | The plan's rate times its quantity, divided by **Visits per month** | R800 a month, 4 visits: R200 |
| **Target rate per man-hour** | The Item's rate, else the Company's | R200 |
| **Budgeted man-hours** | Visit revenue divided by the target rate | 1 |
| **Allocated hours** (each crew row) | Budgeted man-hours divided by the number of crew | Two people: 0.5 each |

> **Note:** If neither the Item nor the Company has a target rate, saving stops with "Set a target rate per man-hour on Item … or on the default Company". If the plan has no visits per month, it names that field.

The visit keeps the revenue and rate it was saved with. Changing a price or rate later does not change past visits.

## 3. After the visit

1. Set **Status** to **Completed**.
2. Fill in **Arrival time** and **Finish time**, the **Summary**, **Notes** and **Team note**, and add the **Tasks**.
3. On the **Photos** tab, attach the **Before photo** and **After photo**. They are private: only staff and this customer can open them.
4. Fill in **Actual hours** for each crew member. A row left blank counts the time on site (finish minus arrival).
5. Select **Save**.

<img src="../images/guides/service-visit-desk-light.webp" alt="A Service Visit in Desk with the tabs Details, Photos and Crew and budget. Details shows Customer, Property, Subscription and Service on the left, Scheduled date, Window start and end and Status Upcoming on the right, and the Outcome section under them">

**Actual man-hours**, **Hours variance** (budgeted minus actual; below 0 means it took longer) and **Revenue per man-hour** then show how the visit went. The customer never sees these fields.

### Tasks come from the plan

Each item has **Visit tasks** (on the **Item** form, under **Target rate per man-hour**): what the crew does for that item on a visit, one task a row. A new visit copies the tasks of every item on its subscription's plan, so a plan without the pavement weed control add-on gets no weed control task. Items billed once a month (GreenCare, the monthly add-ons) put their tasks only on the first Upcoming or Completed visit of each calendar month. A visit you save with tasks keeps them.

When you change a subscription's plan and save it, the tasks of its **Upcoming** visits from today on are worked out again. Completed, Skipped, Rescheduled and past visits keep theirs. Editing an item's own tasks reaches future visits the next time the subscription is saved.

## 4. When a visit does not happen

A visit is never deleted and its date never changes. The portal and the buttons below keep what was planned. **Delete** is refused for a visit that is not Upcoming, or that has an arrival, photos, crew hours, a customer request or a visit moved to it. Only a new, untouched visit made by mistake can still be deleted.

- **Skipped**: the visit did not happen, also when the customer cancels it. Saving asks for a **Reason**, which the customer sees.
![A Rescheduled Service Visit in Desk: no Reschedule button, a link to the new visit](../images/guides/service-visit-rescheduled-desk-light.webp)

- **Rescheduled**: select **Reschedule** on an **Upcoming** visit, pick the new date and a **Reason** from the list (Rain, Breakdown, Public holiday, Staff off, Other). The old visit becomes **Rescheduled** with a link to the new one, and the new visit carries the same property, plan, service, window, crew, notes, team note, tasks and budget. The customer gets the **Visit Moved** message with the new date and the reason, in the app and, when you switch them on, by email and WhatsApp. When the whole day is rained off, move each visit of the day the same way.

## 5. When a customer skips or asks to move a visit

Customers skip a visit or ask to move it in the portal (spec 042). Everyone whose role can change a Service Visit (Dispatcher and System Manager) gets a **ToDo** linked to the visit, and when Raven is installed the bot **Evergro Portal** posts it in the channel **Skip and reschedule requests**.

- A **skip** is done at once: the visit is **Skipped** and **Customer request** says **Skipped by customer**. Close the ToDo once the crew knows.
- A **request to move** waits for you. The Service Visit list shows it orange as **Reschedule requested**, and the visit shows the date asked for and the customer's note.

![A Service Visit in Desk with a reschedule request: the orange headline, Accept reschedule and Decline reschedule](../images/guides/reschedule-request-desk-light.webp)

- **Accept reschedule** makes a new visit on the asked date (same property, plan, window and crew) and marks this one **Rescheduled** with a link to it.
- **Decline reschedule** asks for a reason, which the customer sees. The visit stays on its date.
- A request is open only while the visit is **Upcoming**. When you set the visit to **Skipped**, **Completed** or **Rescheduled** by hand, the request closes: its ToDos close, the visit no longer says **Reschedule requested** in the portal, and the bot replies in the request's Raven thread that it is closed and why (spec 045).

Either answer closes the request's ToDos and tells the customer in the portal's notifications, and as a push when they allowed visit reminders ([See your notifications](see-your-notifications.md)). The cut-offs and the window are in **Evergro Portal Settings > Skip and reschedule**: skip cut-off 0 hours, reschedule cut-off 48 hours, window 14 days.

## 6. Related pages

- [Close the day's visits](close-the-days-visits.md)
- [See your visits](see-your-visits.md)
- [Doctypes and fields](../reference/doctypes.md#service-visit)
