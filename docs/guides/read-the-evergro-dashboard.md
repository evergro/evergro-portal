---
title: Read the Evergro dashboard
---
The **Evergro** workspace in Desk opens with an **At a glance** row of number cards and one chart. Click a card and Desk opens the list of exactly the records it counted, with the same filters. The cards are standard files in the app, so a migrate keeps them up to date and edits made on a site are overwritten.

## The cards

| Card | List it opens | What it counts |
| :--- | :--- | :--- |
| Active Subscriptions | Subscription | Status **Active** or **Past Due Date** |
| Visits This Week | Service Visit | Scheduled date in this week |
| Visits Skipped or Rescheduled This Month | Service Visit | Status **Skipped** or **Rescheduled**, scheduled this month |
| Quotes Open | Quotation | Submitted quotes with status **Open**. A quote past its valid date stays here until staff close it |
| Quotes Accepted This Month | Quotation | Status **Ordered** or **Partially Ordered**, last changed this month (the accept time is not stored on its own) |
| Waitlist Leads | CRM Lead | Status **Waitlist** |
| Portal Logins | User | Enabled Website Users with the **Customer** role: one per login, not per customer |
| Payments Failed This Month | Paystack Payment Log | Status **Failed**, last changed this month |
| Cards Expiring Next Month | Paystack Customer Authorization | Active saved cards that expire at the end of next month, the same rule as the card-expiring message. The month is worked out in the browser by the card's dynamic filter |

## The chart

**Waitlist by Suburb** groups Addresses by suburb for every Address linked to a CRM Lead. A suburb sits on the Address, not the Lead, and an Address cannot be filtered by its Lead's status, so it also counts leads that are not on the waitlist. For the waitlist alone open the **Waitlist by area** report from the same workspace. Desk charts do not open a list when clicked.

## For developers

The files are in `portal/evergro/number_card/` and `portal/evergro/dashboard_chart/`, and the workspace blocks in `portal/evergro/workspace/evergro/evergro.json`. Every card is a **Document Type** card with `filters_json`, so the click-through list cannot drift from the number. `portal/tests/test_evergro_dashboard.py` checks that each card and its list return the same count.
