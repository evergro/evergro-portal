---
title: Refer a friend and get a discount
---
A customer shares a code with a neighbour. A new neighbour's first cut is free, unless the lawn needs a clean-up first. The customer who referred them gets 10% off their standard visit (mow, edge and blow) for each active friend, up to 100%.

To find it: **Account** > **Refer a Friend** (`/portal/account/refer`).

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. See your discount and share your code

1. Select **Account**, then **Refer a Friend**.
2. The ring shows your discount now. Each friend's status is listed under **People you've referred**.
3. Select the copy button to copy your code, or **Share your referral link**. On a phone this opens the phone's own share sheet, so you can pick WhatsApp, SMS, Instagram and so on. On a computer, which has no share sheet, the link is copied and you see **Referral link copied**. Closing the share sheet does nothing.
4. Or select **WhatsApp** or **SMS** under it. These open WhatsApp or the messages app with the message and the link filled in, on every phone and computer, even where there is no share sheet.

> **Note:** **Referral link copied** shows only when the copy really worked. If the browser refuses to copy, the link appears in a field under the button, already selected, with **Press and hold to copy**. Copy it from there by hand. The share sheet and the browser's clipboard need a secure (https) page, so on the plain http dev site (`http://evergro.local:8000`) Share always copies instead.

<img src="../images/guides/refer-phone-light.webp" alt="Refer a Friend on a phone: a ring showing 10% off your visits, three friends who are pending, paused and active, the referral code with a copy button, how it works, the yellow Share your referral link button, and under it the WhatsApp and SMS buttons">

<img src="../images/guides/refer-share-fallback-laptop-light.webp" alt="Refer a Friend on a laptop after selecting Share your referral link: a green toast at the bottom says Referral link copied, because a computer has no share sheet">

| A friend shows | It means | Discount |
| :--- | :--- | :--- |
| Pending | Not started yet, or no invoice paid yet | None |
| Active | Has a plan, has paid an invoice and has nothing overdue | 10% each |
| Paused | An invoice is overdue | None until they pay |
| Left | No longer a customer | None |

The discount is only on the standard visit. Add-ons such as weed control and fertiliser are not discounted. It is for homes, not businesses.

## 3. For staff: set it up

1. In Desk, open **Evergro Portal Settings**, section **Referrals**. These numbers are the default for every customer. A Campaign of type **Referral discount** replaces the percent and the cap for friends who join through it, and nothing changes for the others. **Standard visit item group** is **Maintenance Services**, where the lawn slices, paving and green waste sit (a migrate sets it when empty; the sync does nothing while it is empty). Beds, GreenCare and add-ons are in other groups, so they are never discounted. The discount is worked out from the rate each invoice line bills, so plans priced from the price list count as well as fixed-price plans. **Discount for each friend** is 10 and **Most discount** is 100.
2. The link a customer shares is `<site URL>/refer/<code>`. A friend who opens it sees "<first name> invited you to Evergro Landscapers", fills in their name, phone, email, street address, suburb and weekly or fortnightly, and sees "Thanks! We'll be in touch soon." The friend never sees more than the referrer's first name. An unknown code shows the same page with no name.
<img src="../images/guides/refer-friend-phone-light.webp" alt="The referral page on a phone: a dark green header saying Lindiwe invited you to Evergro Landscapers and, in yellow, Your first cut is free (unless the lawn needs a clean-up first), then a form with Your name, Cell phone number, Email, Street address, Suburb, How often should we cut set to Weekly, and a yellow Claim my free first cut button">

<img src="../images/guides/refer-friend-laptop-light.webp" alt="The same referral page on a laptop, with the form in a centred white card under the green header">

<img src="../images/guides/refer-friend-thanks-phone-light.webp" alt="The referral page on a phone after sending: the card now says Thanks! We'll be in touch soon.">

3. Each friend becomes a **CRM Lead** with source **Referral** (an existing lead with the same phone or email is reused), with a note holding the code, address and frequency, and a Pending **Customer Referral** that shows its **CRM Lead**. Nobody gets an email or a ToDo yet, so look at the CRM leads. When the lead becomes a customer, open the **Customer Referral** and set **Friend as a customer**. Give the new neighbour's first cut free on their first invoice, unless the lawn needs a clean-up first.
4. Each night, and when a referral is saved, the portal sets **Additional Discount Amount** on the referrer's live subscriptions. ERPNext copies it to every invoice it makes. Do not type a discount on those subscriptions yourself.

## 4. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| No discount on the invoice | **Standard visit item group** is empty, or the plan's item is in another group | Set it as in section 3, step 1. The Error Log shows **Referral discount not applied** |
| A friend stays Pending | **Friend as a customer** is empty, they have no live subscription, or they have not paid an invoice yet | Fill it in, start their subscription, or wait for their first payment |
| A friend is Paused | They have an overdue invoice | The discount returns the night after they pay |

## 5. Related pages

- [API methods](../reference/api.md#get_referral)
