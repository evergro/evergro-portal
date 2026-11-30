---
title: Get help from the office
---
The **Support** tab has two buttons, one to call the office and one to message it on WhatsApp. The numbers come from the company record in ERPNext, so staff change them in one place. The same numbers show on the public promo page.

To find it: **Support** in the side menu on a laptop or at the bottom of the screen on a phone (`/portal/support`).

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. Call or message the office

1. Select **Support**.
2. Select **Call us** to dial the office number, or **Send us a message** to open a WhatsApp chat with the office.

<img src="../images/guides/support-phone-light.webp" alt="Support on a phone: We're here to help, the Call us button, the Send us a message button and the office number 082 925 4447 under them">

A button shows only when its number is filled in. With no WhatsApp number, only **Call us** shows.

## 3. For staff: change the numbers

1. In Desk, open **Company** and select the default company (**Global Defaults** > **Default Company**).
2. Set **Phone No** for the call button.
3. Set **WhatsApp number** for the message button, as digits with the country code and no plus or spaces, for example `27829254447`.
4. Save. The portal shows the new numbers on the next page load.

## 4. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| No **Call us** button | **Phone No** is empty on the default company | Fill it in as in section 3 |
| No **Send us a message** button | **WhatsApp number** is empty | Fill it in as in section 3 |
| The wrong numbers | Staff changed another company | Change the default company named in **Global Defaults** |

## 5. Related pages

- [API methods](../reference/api.md#get_support)
