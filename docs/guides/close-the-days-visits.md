---
title: Close the day's visits
---
Every visit needs an owner in the office. Until somebody closes it, a visit stays **Upcoming** and the customer reads **We are confirming this visit**. This is the **Dispatcher's** daily task.

To find it: Desk (`/app`) > **Evergro** > **Visits to close** (`/app/query-report/Visits%20to%20close`).

## 1. Before you start

- Your user has the role **Dispatcher**. A System Manager adds it under **User** > **Roles**.
- A Dispatcher can read and change visits, and read Route Zones, customers and addresses. They cannot add or delete a visit, or open settings, subscriptions or invoices.
- With no Dispatcher on the site, everyone whose role can change a visit gets the reminder instead.

## 2. Close the visits

The list holds every **Upcoming** visit up to and including today, so you can close the day before you go home. In the morning the same list is your day: check that each of today's visits has a **Window** and a **Crew**.

1. Look at the **Check first** column. **On hold** means an invoice was overdue ([Hold visits](hold-visits-when-overdue.md)). **Asked to move** means a request still waits for an answer. **Today, no arrival yet** means nobody has filled in an arrival time, so check that the crew has been. Open those visits before you decide.
2. Tick the visits that were done.
3. Select **Mark completed**, then **Yes**.
4. Tick the visits that did not happen.
5. Select **Did not happen**, type why, and select **Save**. The customer reads your reason on the visit. To move such a visit to another day, open it and use **Reschedule** instead.

<img src="../images/guides/visits-to-close-desk-light.webp" alt="The Visits to close report in Desk: tick boxes beside each visit, the columns Visit, Date, Customer, Name, Property, Zone, Arrived, Finished and Check first, and the buttons Mark completed and Did not happen">

A message then says how many visits were closed, and lists any that were left with the reason: somebody else closed, moved or skipped it while your list was open, it passed on hold, or the customer asked to move it. Selecting the same visits twice changes nothing.

> **Note:** **Mark completed** records no arrival or finish time. Open the visit to fill them in.

## 3. What the customer is told

| The visit is dated | Mark completed | Did not happen |
| :--- | :--- | :--- |
| Today or yesterday | **Visit done** | **Visit not done**, with your reason |
| Earlier | Nothing | Nothing |

This holds however a visit is completed, so clearing a backlog sends no burst of messages. The messages follow the customer's own [notification choices](choose-your-notifications.md).

## 4. The 17:30 reminder

At 17:30 each Dispatcher has one **ToDo** that lists the visits still open, today's included. The next day the same ToDo is updated, and it closes when nothing is open. No email is sent.

## 5. What the customer sees meanwhile

| The visit | The customer reads |
| :--- | :--- |
| Its date has passed and it is not closed | **We are confirming this visit** |
| Today, with an arrival time and no finish | **The team arrived at 09:10** |
| Today, with an arrival and a finish | **We are confirming this visit** |
| It passed or is held for an overdue invoice | **On hold** |

## 6. Related pages

- [Add a service visit](add-a-service-visit.md)
- [Set up route zones](set-up-route-zones.md), for the time window customers are told
- [See your visits](see-your-visits.md)
