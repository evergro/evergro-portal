---
title: Set up a property
---
A customer's property in the portal is an **Address** linked to the customer. Its plan comes from a **Subscription** that points at the address. Staff set both up in Desk, and the customer sees them under **Account** > **My properties**.

To find it: Desk (`/app`) > **Address**, and Desk > **Subscription**.

## 1. Before you start

- The customer exists, with a login. See [Link a login to a customer](link-a-login-to-a-customer.md).
- The **Subscription Plan** has **Visits per month** (for example 4 for weekly). The portal turns it into how often the crew comes. It is required: a plan with 0 or nothing there will not save ("Set Visits per month … Weekly is 4.").

## 2. Add the address

1. Open **Address** > **Add Address**.
2. Fill in **Address Line 1** (the street) and **City**. Put the suburb in **Address Line 2**: the portal shows "street, suburb", or "street, city" when there is no suburb.
3. Under **Links**, add a row with **Link Document Type** `Customer` and the customer in **Link Name**.
4. Optional: attach a photo of the garden in **Address Image**, and fill in **Access Notes** (gate code, pets, parking). The customer can change the notes in the portal.
5. Select **Save**.

The property shows in the customer's **My properties** at once, oldest address first. A disabled address is hidden.

> **Note:** Give a garden the **Address Type** **Service**: a garden we look after. **Billing** is only where invoices go. A customer has one address: the garden, type **Service**, with **Preferred Billing Address** ticked, so invoices use it too. Add a separate **Billing** address only when invoices go somewhere else (a landlord or a company). When a customer has an address that is not **Billing**, their **Billing** addresses are hidden from **My properties**, unless a running plan points at one. A customer with only **Billing** addresses sees all of them.

## 3. Put a plan on the property

1. Open the customer's **Subscription**.
2. Pick the address in **Service Address**, under **Party**. The list only offers the party's own addresses, and saving refuses an address of another customer.
3. Select **Save**.

<img src="../images/guides/subscription-service-address-desk-light.webp" alt="A Subscription in Desk for the customer E2E Schedule Customer with status Active and the Service Address field set to E2E Schedule Customer-Billing, with the help text The property this plan is for. It must be one of the customer's addresses">

The property now shows the plan, with how often the crew comes and the subscription's status. A property can have several subscriptions, and shows all that are **Trialling**, **Active**, **Past Due Date** or **Unpaid** (the customer sees Trial, Active, Payment overdue and Unpaid). **Cancelled** and **Completed** ones are not shown. What a visit costs is never shown to the customer.

> **Warning:** The address must be linked to the same customer as the subscription. Another customer's address stops the save with "Service Address … is not an address of …". Link the address to the customer first.


## 4. Set the lawn prices

A plan's price follows the size of the lawn. For now the price is per m² of grass; size bands stay ready for later. Choose which in **Evergro Portal Settings** (`/app/evergro-portal-settings`) > **Area pricing** > **Pricing method**: **Per m²** (the default) or **Bands**.

### Per m²

1. Open **Evergro Portal Settings** and go to **Area pricing**.
2. Fill in **Weekly rate per m² (per visit)** and **Weekly minimum per visit**, and the same for fortnightly. A visit costs the grass area times the rate, but never less than the minimum. A month is 4 weekly or 2 fortnightly visits. Leave a rate empty and that frequency has no set price: the office quotes it by hand.
3. Fill in **Weed control rate per m² of paving**: the price of one weed control treatment is the paving area times this rate.
4. Select **Save**.

<img src="../images/guides/area-pricing-settings-desk-light.webp" alt="Evergro Portal Settings in Desk scrolled to Area pricing, under Referrals and Lawns and quotes: the section help text, Pricing method Per m², Weed control rate per m² of paving 0.00, and on the right Weekly rate per m² (per visit), Weekly minimum per visit and Fortnightly rate per m² (per visit), all 0.00, with their help text">

For example, at a weekly rate of R1.50 and a minimum of R200, a 300 m² lawn costs R450 a visit, R1,800 a month; a 100 m² lawn costs the minimum, R200 a visit.

### Bands

With **Pricing method** set to **Bands**, the price comes from size bands instead, and the customer's property card shows its **Size band**.

1. Open **Lawn Area Band** > **Add Lawn Area Band**.
2. Give it a **Band** name such as `100 to 150 m²`, set **From** (included) and **To** (excluded), in square metres. Bands may not overlap and may not leave a gap: the next band starts where the last one ends, and Save names any gap ("Nothing covers 150 to 200 m²."). A lawn smaller than the smallest band or larger than the largest is quoted by hand.
3. In **Plans**, add a row for each frequency, **Weekly** and **Fortnightly**, with the **Subscription Plan** to sell. Create the Subscription Plan first. Its cost is the monthly price. Leave the rows out until the band is priced.
4. Select **Save**.

<img src="../images/guides/lawn-area-band-list-desk-light.webp" alt="The Lawn Area Band list in Desk with two bands, 100 to 150 m² and 150 to 200 m²">

<img src="../images/guides/lawn-area-band-desk-light.webp" alt="The Lawn Area Band 150 to 200 m² in Desk: From 150, To 200, and under Prices a Plans table with Weekly set to Weekly Lawn Care R800 and Fortnightly set to Monthly Garden Care R600">

An Address gets its band when it is saved, from **Lawn area (m²)**. The customer draws the grass and paving in the portal, see [See your properties](see-your-properties.md), or staff draw them on the Address. With shapes drawn, **Lawn area** and **Paving area** are worked out from them on save. With nothing drawn, staff may type **Lawn area**.

## 5. Measure or check the lawn and paving

The Address form in Desk has a **Lawn and property** section with the same measuring map as the portal: an address search, a crosshair in the middle of the map, **Grass** and **Paving** with their totals, **Move pin**, **Add point**, **Undo**, **Finish** and **Delete shape**, across the whole form.

1. Open the customer's **Address** and scroll to **Lawn and property**, under the address. It holds the property photo, access notes and **Route zone** (see [Set up route zones](set-up-route-zones.md)), then **Lawn area**, **Paving area**, **Area band** and **Verified by staff**. **Lawn map** follows across the whole form, and **Map pin** (folded) holds the latitude and longitude.

<img src="../images/guides/address-property-desk-light.webp" alt="The Lawn and property section of an Address in Desk: Access Notes and, under it, Route zone set to Demo Tuesday zone with its help text; on the right Lawn area 296.0, Paving area 120 and the unticked Verified by staff check box; the Lawn map starts below">

2. Check the shapes the customer drew, or draw them yourself: click the map at each corner (or put the crosshair on it and select **Add point**), then click the first point, **Finish** or press **Enter**. Select **Grass** or **Paving** first. Click a shape's size in the list under the map to drag its corners, change its type or delete it; the map shows no sizes on the shapes. The cursor over the map is a crosshair while you draw. To move the pin, select **Move pin**, move the map until the pin is on the house, and select **Done**. **Backspace** takes the last point off and **Esc** drops the shape you are drawing.
3. Select **Open full screen** for more room, and **Close full screen** to go back.
4. Tick **Verified by staff** and select **Save**. **Lawn area** and **Paving area** are worked out from the shapes and the band follows the grass.

<img src="../images/guides/address-measure-desk-light.webp" alt="The Lawn map of an Address in Desk: the address search and Open full screen, a satellite map with green grass shapes and a brown paving shape and no labels on them, then the Grass, Paving and Garden beds buttons with their totals, Move pin, Add point, Undo, Finish and Delete shape, the help text, and a row with each shape and its size">

Once **Verified by staff** is ticked and saved, nobody can change the drawing: the customer sees it read only, the portal refuses a change with "Verified by Evergro. Contact us to change it.", and the server refuses a changed drawing from Desk too. Only Sales Users and System Managers get the map key.

## 6. See a verified drawing

A verified Address still shows its map, read only, so you can check what was approved. A green line above it says "Verified by staff. To change the drawing, untick **Verified by staff** and save, then tick it again."

1. Open the Address and scroll to **Lawn map**. The pin and every shape show in their colours with their sizes, and **Grass**, **Paving** and **Garden beds** show their totals under the map.
2. Use **+** and **−**, or scroll, to zoom. Type a place in **Search for an address** and press **Enter** to move the map there; the search never moves the pin and does not change the form.
3. To change the drawing, untick **Verified by staff** and select **Save**. The drawing tools come back. Tick it again when you are done.

<img src="../images/guides/address-verified-map-desk-light.webp" alt="A verified Address in Desk: a green line saying Verified by staff and how to change the drawing, the address search and Open full screen, a satellite map of a park with a 120 m² grass shape, a 30 m² paving shape and the pin, and under it the totals Grass 120 m², Paving 30 m² and Garden beds 0 m² with zoom out and zoom in buttons">

Once the drawing is verified, a property with no plan is priced: the customer sees **Your price** in the portal, and **Evergro** > **Make maintenance quote** on the Address makes the quote. See [Quote from a verified property](quote-from-a-verified-property.md).

## 7. Related pages

- [Quote from a verified property](quote-from-a-verified-property.md)

- [See your properties](see-your-properties.md)
- [Add a service visit](add-a-service-visit.md)
- [Doctypes and fields](../reference/doctypes.md#custom-fields-today)
