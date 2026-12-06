---
title: See every zone and property on one map
---
The **Map** view of **Route Zone** shows all zones, every customer property with a pin and everyone waiting, so staff see which areas we cover, which properties have no zone and where demand is.

To find it: Desk (`/app`) > **Route Zone** (`/app/route-zone`) > the view switcher (**List View**) > **Map** (`/app/route-zone/view/map`). It is for **Sales User**, **Sales Manager** and **System Manager**; anyone else is refused.

## 1. Before you start

- At least one zone is drawn, see [Set up route zones](set-up-route-zones.md).
- A property shows only when its **Address** is enabled, has a map pin, and is linked to a **Customer** or to a waitlisted **CRM Lead**.

## 2. Read the map

1. Open the view. It zooms out to show every zone and dot.
2. Read the zones: each is a white area with its name and a short weekday badge, such as "Tue". An inactive zone is fainter.
3. Read the dots. The legend under the map counts each colour.

| Dot | Meaning |
| :--- | :--- |
| Dark green, **In a zone** | A customer property with a **Route zone**, with or without a running subscription |
| Red, **No zone** | A customer property with no **Route zone** |
| Yellow, **Waiting** | A property of a lead on the waitlist |

<picture>
  <source srcset="../images/guides/zone-map-desk-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/zone-map-desk-light.webp" alt="The Route Zone Map in Desk with demo data: a search box, a satellite map with place names showing two zones, Demo Tuesday zone and Demo Thursday zone, dark green, red and yellow dots, and a legend that counts In a zone, No zone and Waiting">
</picture>

A zone's name sits at the top edge of the zone and moves to a free spot so it never covers a dot. It is drawn under the dots. A zone too small for its name at the current zoom shows the name just above or below it. Zoom in to see it inside.

<picture>
  <source srcset="../images/guides/zone-map-names-desk-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/zone-map-names-desk-light.webp" alt="The Route Zone Map zoomed in on Demo Tuesday zone: its name and a Tue badge sit along the top edge of the zone, and the dark green dots in the middle of the zone are clear of it">
</picture>

## 3. Find something

1. Type in **Search a zone, customer or address**. Matching zones, customers and waiting people are listed first, then Google's addresses.
2. Pick a result, or press **Enter** for the first one. The map moves there. A result of our own also opens its card.

Our own matches are searched in the browser and cost nothing. Press **Enter** on text that matches nothing of ours to search Google. **No place found** means Google found nothing; **Search is not available right now** means Google refused the search.

## 4. Open a card

1. Click a zone or a dot.
2. Read the card, and select one of its buttons to open the record. **×** closes it.

| Clicked | The card shows | Buttons |
| :--- | :--- | :--- |
| Zone | Name, weekday, crew, active, number of properties and of people waiting | **Open zone** |
| Property | Customer, address, zone, running subscription | **Open customer**, **Open address**, and **Open zone** and **Open subscription** when there is one |
| Waiting | Lead, address | **Open lead**, **Open address** |

<picture>
  <source srcset="../images/guides/zone-map-card-desk-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/zone-map-card-desk-light.webp" alt="The Route Zone Map zoomed to one demo property, with its card showing the customer Demo Customer B, the address, the zone, the running subscription and the buttons Open customer, Open address, Open zone and Open subscription">
</picture>

A zone's **Properties** counts the properties on this map whose **Route zone** is that zone. **Waiting** counts the waiting pins inside its area. The counts under the map on a zone's own form can differ: they count only properties with a running subscription.

> **Note:** The map shows what was saved when you opened it. Reopen the view after you change a zone or an Address.

## 5. Related pages

- [Set up route zones](set-up-route-zones.md)
- [See the waitlist](see-the-waitlist.md)
- [Cap what Google Maps can cost](cap-google-maps-spending.md)
- [`get_zone_map`](../reference/api.md#get_zone_map)
