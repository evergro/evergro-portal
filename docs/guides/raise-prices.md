---
title: Raise prices from a date
---
A **Price Increase** changes every price from one day, shows what each customer will pay before anything changes, and tells them. It is for a **Sales Manager**, in Desk > **Evergro** > **Price Increase** (`/app/price-increase`).

## 1. Before you start

- Customers get at least 30 days of notice: **Days of notice for a price increase** in **Evergro Portal Settings** > Pricing. An earlier date is refused.
- Plans made before one-line packages must be moved first. The preview lists them under **Not changed**.

## 2. See what would change

1. Select **New**. Fill **Percent** (8 for 8%) and **From**.
2. Leave **Only for some customers** empty to raise the rate card and everyone. Fill a package, frequency, customer group or route zone to raise only those customers: the rate card and the add-ons then stay as they are.
3. Untick **Include add-ons** or **Include the minimum for a visit** to leave those out. Tick **Also raise custom prices** to raise hand prices by the same percent. Every plan moved from before the packages has a custom price, so without this tick those customers do not rise.
4. Save. Nothing changes yet.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../images/guides/price-increase-desk-dark.webp">
<img src="../images/guides/price-increase-desk-light.webp" alt="A Price Increase draft in Desk: Percent 8, From 01-03-2027, the ticks for add-ons, the minimum for a visit and custom prices, and the Preview with the number of customers and the month now and from the date">
</picture>

Read the preview:

- **Rate card**: each item now and new. Rates are whole cents, so R0.10 becomes R0.11, which is 10%. The minimum for a visit is whole rand.
- **Customers**: the whole month, now and new. Open a row to see the package price alone. A price is worked out again from the new card and the property's checked drawing.
- **Check** is ticked when a change is more than 1 point away from your percent, for example because the lawn was drawn again, or because the plan still has several rows. Untick **Raise** to leave that customer's package price as it is. Add-ons are everybody's price, so they still rise.
- **Not changed**: with the reason, such as a custom price, a plan that is ending, or a property without a checked drawing.

Save again after you untick somebody.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../images/guides/price-increase-customers-desk-dark.webp">
<img src="../images/guides/price-increase-customers-desk-light.webp" alt="The Customers table of a Price Increase: one row a customer with Raise ticked, the month now, the month new, the change in percent and the Check tick">
</picture>

## 3. Submit

Select **Submit**. It writes the new prices with the start date on them. If a price or drawing moved since your last save, it stops and asks you to save and check again.

The first invoice whose **period** starts on or after the date bills the new price. A customer billed on the 12th pays the new price on 12 February when it starts on 1 February. A yearly plan keeps its price until it renews.

## 4. Tell the customers

Select **Send notice**. It shows the words the first customer will read, how many customers get it, whether email and WhatsApp are on, and who has no login. Nothing is sent until you select **Yes**.

- The notice always shows in the customer's portal.
- The email is the **Notification** `Price Change`, and the WhatsApp is the **WhatsApp Notification** `Price Change`. Both ship off. Read them, then switch them on before you send.
- A customer who switched off payment messages by email or WhatsApp does not get that one.
- Phone the customers without a login yourself.
- **Told** is ticked on each row. Selecting **Send notice** again tells only the ones who were not told.

## 5. Undo

Before the date, select **Cancel**. It deletes exactly the prices this increase wrote. One that an invoice already used, or that somebody changed since, stays, and the message names it. If you had sent the notice, tell the customers.

From the date on it cannot be cancelled. Make a new one with a negative percent.

## 6. Who buys in between

A customer who buys, or changes plan, after you submit pays the old card. A daily job makes one **ToDo** for you with those plans. Open each **Subscription** on or after the date and select **Price** > **Return to rate card**, or leave them at the price they bought at.

## 7. Related pages

- [Give a customer their own price or a discount](hand-prices.md)
- [Price the packages](price-packages-and-offer-questions.md)
- [Every message we send a customer](messages-catalogue.md)
