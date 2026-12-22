---
title: Quote from a verified property
---
Once staff have checked a property's drawing of grass, paving and garden beds, the price list prices it: **Make maintenance quote** on the Address makes the quote in one click, and **Start subscription** on the accepted quote makes the plan in one more. The prices are the same Item Prices the offer page uses, so the office, the offer page and the customer's portal show the same rand.

To find it: Desk > **Address** > the property > **Evergro** button group, and Desk > **Quotation** > the submitted quote > **Evergro**.

## 1. Before you start

- The property's drawing is checked: **Verified by staff** is ticked and saved (see [Set up a property](set-up-a-property.md#5-measure-or-check-the-lawn-and-paving)). When a customer or a visitor saves a new drawing, the **Quote follow-up agent** in **Evergro Portal Settings** gets a ToDo "Check the drawing of …". It closes when you verify the drawing. A waitlisted pin (outside every zone) gets no ToDo.
- The Address has a **Route zone**, so the subscription has a visit day (see [Set up route zones](set-up-route-zones.md)).
- You have **Sales User** (to quote) and **Accounts User** or **Accounts Manager** (to start the subscription). ERPNext gives Sales User no rights on Subscription.
- Each package item (`PKG-…`) or the Company has a **target rate per man-hour**, for the visit budgets.

## 2. Make the customer (a lead's property)

A property from the offer page belongs to a **Lead**. You can quote the lead directly: ERPNext makes the Customer when the quote is accepted. Make the customer first only if you want it before the quote.

1. Open the Address. **Evergro** > **Make customer** shows when the drawing is verified and the Address has a Lead and no Customer. This step is optional.
2. Select it. The Customer is made from the lead's name (named by the customer code), in Customer Group **Residential**, and linked to the Address and to the lead's Contact (one with the same email or mobile, else a new one). ERPNext marks the lead **Converted**. Selecting it again, or on another property of the same lead, finds the same Customer.

## 3. Make the quotation

1. On the Address, select **Evergro** > **Make maintenance quote** (shown when the drawing is verified and the Address has a Customer or a Lead; a quote to a Lead is addressed to the Lead, and accepting it makes the Customer, Contact and Address links).
2. Choose the **Recommended frequency**. The table shows the three packages for the drawing, a month and a visit, with the **Recommended** one marked: the smallest package that looks after everything drawn.
3. Choose the **Recommended plan** (Standard is the usual choice) and tick any **Add-ons**. Each add-on shows its price a month, or once-off for the clean-up.
4. Select **Make maintenance quote**. The Draft Quotation opens.

The quote holds every plan that has a price, Essential, Standard and Premium, at both weekly and biweekly: six options. Each line carries an option in **Choice group** (for example `plan:PKG-STANDARD:Weekly`), and the lines of the plan you recommended are ticked **Recommended**. Only the recommended plan counts in the quote's total. On the quote page the customer sees the three plans and the Weekly or Biweekly switch, exactly as on the offer page, opens on your recommended plan, and the total follows their pick. When they accept, the Subscription is made for the plan they picked, and the other options leave the accepted quote. The prices are worked out here, never taken from the customer's browser. Add-ons are on every option.

<img src="../images/guides/address-make-quotation-desk-light.webp" alt="The Make quotation dialog on an Address in Desk: Frequency Weekly, Package Premium, a table with Essential R1 740 a month and R435 a visit, Standard R1 916 a month and R479 a visit marked Recommended, Premium R2 456 a month, and the add-ons with their prices, the clean-up R650 once-off and Weekly Dog Poop Scoop R250 a month ticked">

The quote is on **Standard Selling**, with the property as its **Shipping Address** and the lead's offer as its **Campaign** when there was one. Its lines are a month of the package:

| Line | Quantity | Rate |
| :--- | :--- | :--- |
| The package, for example `PKG-PREMIUM`, named "Premium Yard Maintenance - Weekly" or "- Biweekly" | the visits a month (4 or 2) | R0 |
| Each lawn slice the lawn reaches, paving, and for Essential and Premium the beds | whole m² a visit × visits a month | the Item Price per m² |
| GreenCare for the lawn's size (Premium) | 1 | the Item Price a month |
| Top-up (`CHG-CALLOUT`) up to the package's price for a visit: the R100 minimum, the biweekly uplift, and for Standard everything it adds to Essential (flower bed maintenance and hard surface weed control) | the top-up in cents × visits a month | R0.01 |
| Each add-on | 1 | its Item Price a month, or once-off |

For example, a 100 m² lawn on Essential, weekly: 400 m² at R0.80 (R320) and 8,000 cents of top-up (R80), R400 a month: R100 a visit. Check the lines and **Submit** the quote. The follow-up emails and ToDos of [Follow up open quotes](follow-up-open-quotes.md) then run.

## 4. Start the subscription

1. When the customer accepts, open the submitted Quotation and select **Evergro** > **Start subscription**.
2. **Start date** is the zone's next open day at least **First visit lead days** (Evergro Portal Settings, 2) from today; the four next open days are listed under it. Change it if the customer asked for another day.
3. Select **Start subscription**. The Subscription opens.

<img src="../images/guides/quotation-start-subscription-desk-light.webp" alt="The Start subscription dialog on a submitted Quotation in Desk: Start date 08-12-2026 and the zone's next open days 08-12-2026, 15-12-2026, 22-12-2026 and 29-12-2026, over the quote lines PKG-PREMIUM 4, the lawn slices, paving, beds, GreenCare and the poop scoop">

The Subscription has one plan row for each quote line with the same quantity, the property as its **Service Address**, **Create service visits** ticked, and the invoice at the start of each month. Its visits are made at once and show on the customer's Schedule; each visit's budget is the package's weekly lines (GreenCare, once a month, is not a visit). The quote's **Subscription** field names it, and the quote is followed up no more. A once-off add-on (the clean-up) is not on the subscription: a message names it, and you invoice it once.

The plans are **Subscription Plans** priced **Based On Price List** (`Standard Selling`): one for each slice and frequency, each package, GreenCare and the monthly add-ons. They hold no money. A new Item Price (for example the 1 March increase, see [Price packages](price-packages-and-offer-questions.md#3a-add-a-dated-increase-for-example-1-march)) changes every next invoice from its date.

> **Note:** Customers who already have a plan keep its price. Only a property with no running plan is priced from the drawing.

## 5. After a sign-up from an offer

A visitor with a price can sign up on the offer page themselves (see [Sign up from an offer](sign-up-from-an-offer.md)). Nobody types anything, but four things come to staff:

| What | Where it shows | What to do |
| :--- | :--- | :--- |
| The drawing is the visitor's own | A ToDo "Check the drawing of …" for the **Quote follow-up agent** | Check it and tick **Verified by staff**. The price is worked out again. Within 10% of the price the customer signed up at, nothing changes: they keep their price. More than 10% either way, or a drawing that now needs a quote by hand, makes a ToDo "Phone {customer}: verified price R…, signed up at R…" on the Subscription. Agree it with the customer, then change the quantities on the Subscription's plan rows |
| The offer's reward and deals | **First invoice discount** on the Subscription's plan rows | Nothing. The first invoice takes each percent as the line's discount, then the field is cleared, so the second invoice is full price. A free first cut is 25% of the visit lines weekly and 50% fortnightly; GreenCare and add-ons are not visit lines. The referral discount stays on the Subscription and applies as well |
| A deal the plan cannot carry | A ToDo on the Subscription: a coupon to apply, or a free add-on that is not on the plan | Give it by hand on the first invoice, then close the ToDo |
| How they paid (spec 043) | The Subscription's plans: "…, paid yearly" plans bill a year; a first invoice already made at sign-up for the month or the year | Nothing. A yearly invoice bills twelve months of each row and takes the **Discount for Pre-paying a year** (Evergro Portal Settings) and one month of the offer as the invoice's **Additional Discount Amount**, with the referral discount. A month or a year paid now was paid in the Paystack checkout, which saved the card |
| A clean-up before the first cut | A submitted **Sales Order** with the first visit day as **Delivery Date** | Nothing. On that day a daily job makes and submits its Sales Invoice, due that day. The card is charged by the overdue collection (a notice, then the charge) |

The customer's billing day is the first visit's day of the month (the 29th to the 31st mean the end of the month), and the Customer has a Comment "Terms accepted: …" with the words they accepted.

## 6. Related pages

- [Sign up from an offer](sign-up-from-an-offer.md)

- [Set up a property](set-up-a-property.md)
- [See your properties](see-your-properties.md): the customer's **Your price**
- [Follow up open quotes](follow-up-open-quotes.md)
- [Price packages and offer questions](price-packages-and-offer-questions.md)

## A price set by hand

Use this when the price was agreed with the customer and is not the rate card's. The property needs no drawing, but it needs a Route Zone before the quote can be accepted.

1. On the Lead, Customer or Address, select **Evergro** > **Quick quote**.
2. Choose the property, type a price a month for each package and frequency you offer, and give one reason. For a Premium price also choose the GreenCare size. The customer never sees the reason.
3. Select **Make quote**, check the Draft Quotation, submit it and send its link as usual.

A price whose visit work (the price less GreenCare) is below the visits times the minimum visit charge can only be submitted by a **Sales Manager**. Accepting writes the customer's price as **Custom**, with the reason and a review date 12 months on. It does not change with the rate card, and the customer cannot upgrade it or use **Your price**: they are asked to call or WhatsApp us.

On a running Subscription, **Price** > **Set price by hand** changes the price from the next period start, and **Price** > **Return to rate card** goes back to today's rate card from the next period start (the drawing must be verified). A price changed in Desk on the Item Price is marked Custom too.

