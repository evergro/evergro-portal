---
title: Invite customers to the portal
---
Staff give customers their portal login from Desk. You need the **System Manager** role, because an invite creates a login. Nothing is sent until you run the action.

To find it: Desk (`/app`) > **Portal Rollout** report, then the **Customer** list.

## 1. See who can use the portal

Open the **Portal Rollout** report. Leave **Subscribers only** ticked to see paying customers, or untick it to see everyone. Filter by **Customer** or **Status**.

<img src="../images/guides/portal-rollout-report-light.webp" alt="The Portal Rollout report in Desk with five demo customers, their status, email, mobile, upcoming visits, next visit and a saved card tick">

| Status | Meaning | What you do |
| :--- | :--- | :--- |
| No email | The customer's primary contact has no valid email | Ask the customer for it by phone or WhatsApp, type it on the customer's primary Contact, then invite |
| Ready to invite | There is an email and no login yet | Invite |
| Invited | A login exists and the customer has never logged in | Wait, or send the invite again |
| Active | The customer has logged in | Nothing |

The columns **Upcoming visits** and **Next visit** show who still has nothing to see on Schedule. Log their visits first (see [Add a service visit](add-a-service-visit.md)). **Saved card** is a tick when the customer has an active card.

## 2. Invite

1. Open the **Customer** list and tick the customers.
2. Select **Actions** > **Invite to portal**.
3. A dialog lists each customer and what happened: **Invited**, **Already invited**, **Already active**, **No email**, **Linked to an existing login** or **Failed** with the reason.

Running it twice never sends two emails. The customer gets one email with a **Set my password** link and a **Save my card** link. The set-password link works for 7 days.

## 3. Send the invite again

If the link ran out or the email was lost, tick the customer and select **Actions** > **Send invite again**. Only customers with the status **Invited** get a new email.

## 4. From the command line

`bench --site <site> execute portal.services.rollout.invite_customers --kwargs "{'customers': ['Customer name']}"`

Add `'resend': True` to send again.

## 5. What the customer does

They open the email and choose a password, and the portal opens straight away (staff go to Desk instead). Later they log in at `/login`. The card link takes them to **Account > Payments** to save a card.
