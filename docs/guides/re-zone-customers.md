---
title: See properties by zone and re-zone customers
---
Every property we serve belongs in a **Route Zone**, so its visits fall on the zone's weekday. The **Properties by zone** report lists each served property with its zone and pin, and is the work list for giving the existing customers their pins and zones. The zone map shows where the zone's properties are.


**What is missing before visits.** The column **Missing for visits** lists what each running plan still needs: Service Address, map pin, route zone, verified drawing, **Create service visits** ticked and first payment. Tick **Not ready for visits** to see only those. Running plans with no Service Address are listed too. The same list shows at the top of the Subscription.
To find it: Desk (`/app`) > search **Properties by zone** (`/app/query-report/Properties by zone`). Sales User, Sales Manager and System Manager can open it.

## 1. Before you start

- The zones are drawn, see [Set up route zones](set-up-route-zones.md).
- A property shows in the report when a running subscription (Trialling, Active, Past Due Date or Unpaid) has it as its **Service Address**.

## 2. Read the report

One row per property: the **Address**, the street, the **Customer**, the **Zone** and its **Weekday**, **Pin** (ticked when the Address has a map pin), **Drawing verified**, **Visits a month** and the **Next visit** (the first Upcoming visit from today). At the top, each active zone shows how many served properties it has against its **Capacity per day**, for example "8 properties, 6 a day". A zone with more properties than its capacity shows red: a weekly zone of that size cannot fit in one day.

<img src="../images/guides/properties-by-zone-desk-light.webp" alt="The Properties by zone report in Desk filtered on Demo Tuesday zone: the No pin and No zone ticks, the zone counts Demo Tuesday zone (Tuesday) 1 property, 8 a day, E2E map zone A and B with 0 properties and no limit, E2E offer zone 1 property, and one row: the E2E Schedule Customer address at 24 Jacaranda Lane, Demo Tuesday zone, Tuesday, pin ticked, drawing not verified, 4 visits a month and the next visit">

## 3. Re-zone the customers who have no pin

1. Tick **No pin**. The list is every served property still without a pin. (On production none have one yet: the pin fields arrive with the go-live, spec 038.)
2. Open the **Address**, place the pin on the map (see [Set up a property](set-up-a-property.md)) and **Save**. The **Route zone** fills itself from the pin.
3. Refresh the report: the row leaves the list. Tick **No zone** to see properties with a pin outside every zone; draw a zone for them or set **Route zone** by hand.

## 4. The properties on the zone map

On a **Route Zone** form, the map under **Area** shows the zone's served properties as dark green dots and the people on the waitlist whose pin is inside the zone as yellow dots. Under the map it counts them, for example "14 properties · 3 waiting". The dots cannot be clicked: the report says who they are.

## 5. Move a property to another zone

Set **Route zone** on the Address to the new zone and **Save** (or move the pin, clear **Route zone** and save). When the new zone works on another weekday:

- Visits up to the notice date stay as they are. The notice date is today plus **Zone change notice days** in Evergro Portal Settings (7 by default).
- After it, the **Upcoming** visits nobody has touched (no arrival time, no photos, no crew hours) are marked **Rescheduled** (reason: your property's route day changed) and made again on the new weekday as new visits; each old one links to the nearest new one. Nothing is deleted. A week that kept its old visit gets no second one. Completed, Skipped, Rescheduled and touched visits never move.
- The customer gets one email, **Visit day change** (an Email Template you can edit): "From 17 December 2026 our team will visit 8 Oxford Road on Thursdays instead of Tuesdays." It goes to the customer's email, else their first portal login, and only when **Visit reminders** by email is on in their notification settings.

Only subscriptions with **Create service visits** ticked move: visits typed by hand are not moved, because nothing would make new ones. A move to a zone with the same weekday changes nothing and sends nothing. Saving the Address again sends nothing more.

## 6. Related pages

- [Set up route zones](set-up-route-zones.md)
- [See the waitlist](see-the-waitlist.md)
