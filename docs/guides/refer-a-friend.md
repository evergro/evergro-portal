---
title: Refer a friend and get a discount
---
A customer shares a code with a neighbour. A new neighbour opens the shared link, sees the referral offer and signs up themselves; their first cut is free unless they choose a clean-up first. The customer who referred them gets 10% off their standard visit (mow, edge and blow) for each active friend, up to 100%.

To find it: **Account** > **Refer a friend** (`/portal/account/refer`).

## 1. Before you start

- Your login is linked to a customer. Staff do this in [Link a login to a customer](link-a-login-to-a-customer.md).

## 2. See your discount and share your code

1. Select **Account**, then **Refer a friend**.
2. The ring shows your discount now. Each friend's status is listed under **People you've referred**.
3. Select the copy button to copy your code, or **Share your referral link**. On a phone this opens the phone's own share sheet, so you can pick WhatsApp, SMS, Instagram and so on. On a computer, which has no share sheet, the link is copied and you see **Referral link copied**. Closing the share sheet does nothing.
4. Or select **WhatsApp** or **SMS** under it. These open WhatsApp or the messages app with the message and the link filled in, on every phone and computer, even where there is no share sheet.

> **Note:** **Referral link copied** shows only when the copy really worked. If the browser refuses to copy, the link appears in a field under the button, already selected, with **Press and hold to copy**. Copy it from there by hand. The share sheet and the browser's clipboard need a secure (https) page, so on the plain http dev site (`http://evergro.local:8000`) Share always copies instead.

<img src="../images/guides/refer-phone-light.webp" alt="Refer a friend on a phone: a ring showing 10% off your visits, three friends who are pending, paused and active, the referral code with a copy button, how it works, the yellow Share your referral link button, and under it the WhatsApp and SMS buttons">

<img src="../images/guides/refer-share-fallback-laptop-light.webp" alt="Refer a friend on a laptop after selecting Share your referral link: a green toast at the bottom says Referral link copied, because a computer has no share sheet">

| A friend shows | It means | Discount |
| :--- | :--- | :--- |
| Pending | Not started yet, or no invoice paid yet | None |
| Active | Has a plan, has paid an invoice and has nothing overdue | 10% each |
| Paused | An invoice is overdue | None until they pay |
| Left | No longer a customer | None |

The discount is only on the standard visit. Add-ons such as weed control and fertiliser are not discounted. It is for homes, not businesses.

## 3. For staff: set it up

1. In Desk, open **Evergro Portal Settings**, section **Referrals**. These numbers are the default for every customer. A Campaign of type **Referral discount** replaces the percent and the cap for friends who join through it, and nothing changes for the others. **Standard visit item group** is **Maintenance Services**, where the lawn slices, paving and green waste sit (a migrate sets it when empty; the sync does nothing while it is empty). Beds, GreenCare and add-ons are in other groups, so they are never discounted. The discount is worked out from the rate each invoice line bills, so plans priced from the price list count as well as fixed-price plans. **Discount for each friend** is 10 and **Most discount** is 100.
2. The link a customer shares is `<site URL>/refer/<code>`. It opens the referral offer, the Campaign **Refer a friend** (type **Referral discount**), at `/offer/<its address>?ref=<code>`. The friend sees "<first name> invited you" above the headline and **First cut free**, and goes through the same steps as any offer: address, questions, the map, the plan and **Start your plan**. The friend never sees more than the referrer's first name. An unknown code shows the same offer with no name. With no running Referral discount Campaign, the link opens the standard page.

<img src="../images/guides/refer-offer-phone-light.webp" alt="The referral offer on a phone: a Refer a friend pill, E2E invited you, the headline Your first cut is on us, a yellow First cut free label, the line A neighbour sent you this. See your price in a minute. Your first cut is free unless the lawn needs a clean-up., and a yellow Get my price button">

3. When the friend signs up, a **Customer Referral** is made at once with the friend's customer (status **Signed up**), the **CRM Lead** and the Campaign, so the Campaign's percent and cap apply. The referrer sees the friend as Pending on **Refer a friend** until the friend has paid an invoice. A friend whose size we quote by hand, or who is outside our zones, becomes a Pending referral with the CRM Lead, as before; when that lead later signs up through any offer, the same referral is completed. The friend's free first cut is the Campaign's deal **Your first cut is free**, taken off the first invoice. A friend whose lawn was last cut **Longer than that** gets the clean-up add-on, locked on, and loses the free first cut, and the plan says so: "Your first cut is not free because you chose a clean-up first." A customer cannot use their own link: their own email or phone gets the neutral "We could not create an account" message.

<img src="../images/guides/refer-offer-clean-up-phone-light.webp" alt="The plan step of the referral offer on a phone with the clean-up add-on chosen: the deal Your first cut is free is struck through, with the line Your first cut is not free because you chose a clean-up first">

4. Each night, and when a referral is saved, the portal sets **Additional Discount Amount** on the referrer's live subscriptions. ERPNext copies it to every invoice it makes. Do not type a discount on those subscriptions yourself.

## 4. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| No discount on the invoice | **Standard visit item group** is empty, or the plan's item is in another group | Set it as in section 3, step 1. The Error Log shows **Referral discount not applied** |
| A friend stays Pending | They asked for a quote and have not signed up, they have no live subscription, or they have not paid an invoice yet | Set **Friend as a customer** when the office signs them up by hand, start their subscription, or wait for their first payment |
| The link opens the standard page | No running Campaign of type **Referral discount** for new clients | Open **Refer a friend** in Campaign and clear its end date, or make a new one |
| A friend is Paused | They have an overdue invoice | The discount returns the night after they pay |

## 5. Related pages

- [API methods](../reference/api.md#get_referral)
