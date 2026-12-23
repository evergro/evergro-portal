---
title: Give a customer their own price or a discount
---
Every customer pays the rate card, unless the office agreed something else. This page is for a **Sales Manager** or a **Sales User** in Desk.

## 1. Choose the right tool

| You agreed | Use | At a price increase |
| :--- | :--- | :--- |
| "R950 a month, whatever happens" | A **hand price** (section 2) | It stays the same, unless you tick **Also raise custom prices** |
| "10% less than everyone, always" | An **agreed discount** (section 3) | It moves with the rate card, because it is a percent |

Do not use a hand price as a discount: the customer is then forgotten at every increase.

## 2. Set a price by hand

A new customer: open the **Lead**, **Customer** or **Address** and select **Evergro** > **Quick quote**. No drawing is needed.

A customer with a plan:

1. Open their **Subscription** and select **Price** > **Set price by hand**.
2. Type the price a month and why. The reason is for staff only.
3. Select **Set price**. It starts with the next billing period.

Below visits times the minimum visit charge, only a **Sales Manager** can save it. The price is then **Custom**: nothing changes it until staff do. **Price** > **Return to rate card** puts the customer back on today's rate card from the next period.

## 3. Give an agreed discount

Only a **Sales Manager** can change it, and they need an Accounts role to save a Subscription.

1. Open the **Subscription** and find **Agreed discount**.
2. Fill **Discount percent**, **Discount a month**, or both, and save.

It comes off every next invoice of the plan, on top of a referral discount:

- A yearly invoice takes twelve months of **Discount a month**, and the percent of the whole year.
- The pause fee is never discounted.
- An invoice never goes below R0.
- An invoice that is already made does not change.

The portal shows the price of the plan before the discount, as it does for a referral. The invoice shows the discount.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../images/guides/subscription-discount-desk-dark.webp">
<img src="../images/guides/subscription-discount-desk-light.webp" alt="A Subscription in Desk with the Agreed discount section filled in">
</picture>

## 4. See who pays what

Open **Evergro** > **Package Prices** (`/app/query-report/Package%20Prices`). It has one row for each running plan with a one-line package: the price, what the rate card says today for the checked drawing, the difference, whether the price is **Rate card** or **Custom**, the reason, who saved it last, the review date, the agreed discount and the next invoice date.

- **Differs from the rate card** shows everyone who pays more or less than the card.
- **Review overdue** shows hand prices whose review date has passed. A hand price gets a review date 12 months ahead. Agree a new price, or return the customer to the rate card.
- An empty **Rate card today** means there is no price to compare with: the lawn has no checked drawing, or it is quoted by hand.
- **No price** as the source means the next invoice of that plan will fail. Add the price first.

Plans made before one-line packages are not in the list.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../images/guides/package-prices-desk-dark.webp">
<img src="../images/guides/package-prices-desk-light.webp" alt="The Package Prices report in Desk: one row a running plan with its price, the rate card's price of today and the source">
</picture>

## 5. Related pages

- [Raise prices](raise-prices.md)
- [Price the packages](price-packages-and-offer-questions.md)
- [Quote from a verified property](quote-from-a-verified-property.md)
