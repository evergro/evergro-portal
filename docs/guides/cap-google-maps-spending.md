---
title: Cap what Google Maps can cost
---
Google bills each map that loads and each lookup. A daily quota cap in Google Cloud stops a bug or an abused key from running up a bill. The owner sets it; the app cannot.

To find it: Google Cloud console > **Google Maps Platform** > **Quotas**, in the project that holds the `google_maps_api_key`.

## 1. Before you start

- You can sign in to the Google Cloud project and edit its quotas.
- The portal and `frappe_paystack` share the key, so a cap counts both apps' calls.

## 2. What the app calls

| API in Google Cloud | What calls it |
| :--- | :--- |
| Maps JavaScript API | Every map: the zone map, the zone and Address forms in Desk, the measuring screens in the portal and the offer |
| Places API (New) | Suggestions while someone types an address, the details of a picked one, and the search when **Enter** is pressed |
| Geocoding API | The search, only when Places refuses or finds nothing |
| Street View Static API | The server's front picture of a customer's property |
| Maps Static API | The server's satellite picture where there is no Street View |

## 3. Set a daily cap

1. In the console, go to **Google Maps Platform** > **Quotas**.
2. Select the API.
3. Select the checkbox of the per day quota.
4. Click **Edit**, enter the new value and click **Submit request**.
5. Do this for each API in the table.

To choose the number, Google suggests dividing the SKU's monthly free usage by 31 and rounding down. For example, 1,000 free events a month is 32 a day.

> **Note:** The console steps and the division are from Google's documentation as read on 2026-12-05 ([usage and billing](https://developers.google.com/maps/documentation/javascript/usage-and-billing), [manage costs](https://developers.google.com/maps/billing-and-pricing/manage-costs)). They were not checked in our console, and the names of each API's quota lines are not verified. Not every API may offer a per day line.

> **Warning:** A budget alert only sends a message. It does not stop spending. Only a quota cap does.

## 4. What happens when a cap is reached

Google refuses further calls until the quota resets. A refused search says **Search is not available right now**. A map that cannot load is not usable, including for customers measuring a lawn, so leave room above normal use.

## 5. What the app already does to save

- One page makes one Google map and moves it between screens.
- Google Maps loads only when a map's box is on screen.
- A place Google found is remembered in that browser for 30 days, then deleted (Google's terms). Suggestion lists and map images are never stored.
- Our own zones, customers and addresses are searched without Google.

## 6. Related pages

- [Set up a new site](set-up-a-new-site.md)
- [See every zone and property on one map](see-the-zone-map.md)
