---
title: Set up a property
---
A customer's property in the portal is an **Address** linked to the customer. Its plan comes from a **Subscription** that points at the address. Staff set both up in Desk, and the customer sees them under **Account** > **My Properties**.

To find it: Desk (`/app`) > **Address**, and Desk > **Subscription**.

## 1. Before you start

- The customer exists, with a login. See [Link a login to a customer](link-a-login-to-a-customer.md).
- The **Subscription Plan** has **Visits per month** (for example 4 for weekly) and bills every month. Without it the portal shows only the plan's name, with no frequency or price per visit.

## 2. Add the address

1. Open **Address** > **Add Address**.
2. Fill in **Address Line 1** (the street) and **City**. Put the suburb in **Address Line 2**: the portal shows "street, suburb", or "street, city" when there is no suburb.
3. Under **Links**, add a row with **Link Document Type** `Customer` and the customer in **Link Name**.
4. Optional: attach a photo of the garden in **Address Image**, and fill in **Access Notes** (gate code, pets, parking). The customer can change the notes in the portal.
5. Select **Save**.

The property shows in the customer's **My Properties** at once, oldest address first. A disabled address is hidden.

## 3. Put a plan on the property

1. Open the customer's **Subscription**.
2. Pick the address in **Service Address**, under **Party**.
3. Select **Save**.

<img src="../images/guides/subscription-service-address-desk-light.webp" alt="A Subscription in Desk for the customer E2E Schedule Customer with status Active and the Service Address field set to E2E Schedule Customer-Billing, with the help text The property this plan is for. It must be one of the customer's addresses">

The property now shows the plan. Each plan row of the subscription is one **Active plan** card. A property can have several subscriptions, and shows all that are **Trialling**, **Active**, **Past Due Date** or **Unpaid**. **Cancelled** and **Completed** ones are not shown.

> **Warning:** The address must be linked to the same customer as the subscription. Another customer's address stops the save with "Service Address … is not an address of …". Link the address to the customer first.

The price per visit is the plan's monthly rate times the quantity, divided by **Visits per month**, the same sum as a [service visit's revenue](add-a-service-visit.md).

## 4. Related pages

- [See your properties](see-your-properties.md)
- [Add a service visit](add-a-service-visit.md)
- [Doctypes and fields](../reference/doctypes.md#custom-fields-today)
