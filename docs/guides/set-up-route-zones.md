---
title: Set up route zones and visits from subscriptions
---
A **Route Zone** is an area on the map that the crew works on one weekday. A property falls in a zone by its map pin. A subscription can then make its own **Service Visits** on that weekday, so nobody types them in, and the customer sees them under **Schedule** in the portal.

To find it: Desk (`/app`) > **Route Zone** (`/app/route-zone`) > **Add Route Zone**.

## 1. Before you start

- The property (**Address**) has its map pin. The customer sets it when they measure the lawn, or staff set it on the Address, see [Set up a property](set-up-a-property.md).
- The subscription has a **Service Address**, and its **Subscription Plan** has **Visits per month** 4 (weekly), 2 (fortnightly) or 1 (every fourth week). Any other number is refused.
- The visit budget has a target rate: **Target rate per man-hour** on the service's **Item**, or **Default target rate per man-hour** on the default **Company**. Without one every visit is refused and the subscription gets none, see [Add a service visit](add-a-service-visit.md).
- Optional: the crew as an **Employee Group** (Desk > **Employee Group**), one row for each employee.

## 2. Draw a zone

1. Open **Route Zone** > **Add Route Zone**, give it a **Zone** name (for example `Sky City North`) and the **Weekday** the crew works it.
2. Under **Area**, type the suburb in **Search for a suburb or place** and pick it from the list, or press **Enter**. The map jumps there; it never zooms closer than a few streets, so a whole suburb fits. You can also scroll to zoom and drag to move. If Google refuses the search, the box says **Search is not available right now** and the browser console names the Google Cloud API to enable; the map still works.
3. The other active zones show faint white with a label "{zone} · {weekday}", so you can draw next to them without drawing over one by accident. They cannot be clicked. Zones may still overlap; a pin in two zones goes to the first by name.
4. Click each corner of the zone, then the first corner, **Finish** or **Enter**. Click the zone's size to drag its corners, or **Delete shape** to start again. Only the first shape is the zone.
5. Optional: pick the **Crew** (an Employee Group) and set **Capacity per day**, the number of visits one zone-day holds (0 is no limit). A new customer is offered the first zone-day with room.
6. Check the **Window start** and **Window end**: the time the customer is told for every new visit. A new zone starts with 08:00 to 12:00. A zone made before these fields has none, and shows **No time window** in the list. When you set or change a window, upcoming visits with no time get it. A visit that already has a time keeps it.
7. Select **Save**.

<img src="../images/guides/route-zone-desk-light.webp" alt="The Route Zone Demo Tuesday zone in Desk: Weekday Tuesday, Active ticked, an empty Crew, Capacity per day 8, each with its help text, and under Area a satellite map with the zone drawn as a green four-sided shape of 2 219 027 m², and the Undo, Finish and Delete shape buttons">

<img src="../images/guides/route-zone-search-desk-light.webp" alt="A new Route Zone in Desk after a search for Parkview, Johannesburg: the search box, a satellite map with the new zone drawn in green over Parkview and, to its right, the faint white outline of Demo Tuesday zone with the label Demo Tuesday zone · Tuesday, and the Undo, Finish and Delete shape buttons">

## 3. Put a property in a zone

Save the customer's **Address**. When **Route zone** (under **Access Notes**) is empty and the address has a pin, it fills with the zone the pin is in. To choose another zone, set **Route zone** by hand: a zone set by hand stays. To let the pin decide again, clear it and save.

<img src="../images/guides/address-property-desk-light.webp" alt="The Lawn and property section of an Address in Desk: Access Notes and, under it, Route zone set to Demo Tuesday zone with its help text; on the right Lawn area 296.0, Paving area 120 and the unticked Verified by staff check box; the Lawn map starts below">

## 4. Let the subscription make its visits

1. Open the customer's **Subscription**.
2. Tick **Create service visits**, under **Service Address**, and select **Save**.
3. Select **Create visits now** to make them at once, or wait for the daily job.

<img src="../images/guides/subscription-create-visits-desk-light.webp" alt="A Subscription in Desk for E2E Schedule Customer, status Active, with the Create visits now button at the top, the Service Address E2E Schedule Customer-Billing and the ticked Create service visits check box with its help text">

Visits are made on the zone's weekday, from today (or the subscription's start) up to **Weeks of visits ahead** in **Evergro Portal Settings** (4 by default), never after the subscription's end date. A fortnightly plan counts every second week from its start, so the dates stay the same. A week that already has a visit for the subscription gets no second one, also when staff typed or moved that visit by hand, so running it again changes nothing. Each visit gets the zone's crew and the budget as usual. Move, skip or delete a visit as before.

> **Note:** A subscription whose address has no zone, or whose plan or budget is not set up, gets no visits. The daily job writes it to the **Error Log** (`/app/error-log`) as "Service visits not created for …" and carries on with the others.

## 5. Public holidays

No first visit day (offer sign-up, Start this plan, a staff quote's start dates) and no day a customer may ask to move a visit to is a public holiday. The days come from the **Holiday List** set as **Default Holiday List** on the Company. A migrate adds South Africa's public holidays of 2026 and 2027 to it, with a Sunday holiday moved to the Monday, and makes **South Africa Public Holidays** for a Company with none. Add an election day or another one-off holiday to that list in Desk (**Holiday List**, the **Holidays** table). Visits a subscription already made are not moved: move one by hand on the Service Visit.

## Related

- [See every zone and property on one map](see-the-zone-map.md)
- [Add a service visit](add-a-service-visit.md)
- [Set up a property](set-up-a-property.md)
- [See your visits](see-your-visits.md)
