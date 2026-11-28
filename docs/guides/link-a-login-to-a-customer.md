---
title: Link a login to a customer
---
A customer can only use the portal when their login is linked to the customer record. Staff do this once, in Desk. A person with several customers is linked to each one.

To find it: Desk (`/app`) > **Customer** > open the customer > **Portal Users** tab.

## 1. Before you start

- You can open the **Customer** list in Desk. Staff roles such as Sales Manager can.
- The person has a login: a **User** with the user type **Website User**, the role **Customer** and their email address.
- For a person with a personal and a business customer, use one login for both. Do not make two users.

## 2. Link the login

1. Open the customer in Desk.
2. Select the **Portal Users** tab.
3. Select **Add Row**, then choose the person's **User**.
4. Select **Save**.

<img src="../images/guides/customer-portal-users-desk-light.webp" alt="The Portal Users tab of the customer Demo Gardens in Desk with one row, the login e2e-multi@example.com">

Repeat on the second customer for a person with two customers. The next time they open the portal they see the **Switch customer** item.

## 3. What the person sees without a link

A person whose login has no customer sees a green screen that says **Your login is not linked to a customer account yet** and a **Log out** button. Link the login, then ask them to log in again.

<img src="../images/guides/not-linked-phone-light.webp" alt="A green screen on a phone saying Your login is not linked to a customer account yet, with a Log out button">

> **Warning:** Check the email in the row is exactly the login's email. The portal matches the logged in user to the row, so a typo in a different user's row links the wrong person.

## 4. Close a customer

To stop a customer showing in the portal, tick **Disabled** on the **Settings** tab. It disappears from the person's list. Their records are not deleted.

## 5. Related pages

- [Switch customer](switch-customer.md)
- [API methods](../reference/api.md#get_customers)
