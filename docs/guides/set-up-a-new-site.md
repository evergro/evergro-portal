---
title: Set up a new site with the setup guide
---
The **Evergro** workspace in Desk has a setup guide that lists, in order, everything a site needs before the offer flow, prices, visits and invites work. Each step opens the right screen, says why it matters, and ticks itself when the data is really there.

To find it: Desk (`/app`) > **Evergro** in the sidebar (`/app/evergro`).

## 1. Before you start

- You are a **System Manager**. A **Sales Manager** sees the guide and its progress too, but some steps open screens only a System Manager may change (the settings, item prices, the Portal Rollout report).
- Use a computer. Frappe shows the guide only on a screen wider than a phone; on a phone the workspace shows the shortcuts and the staff guides.

## 2. Follow the steps

Select a step to read why it matters, then its button. The steps are in the order a site needs them: zones first, because they decide where we work.

| # | Step | What to do | Ticks when |
| :--- | :--- | :--- | :--- |
| 1 | **Draw your Route Zones** | Draw a zone on the map, give it a weekday, keep **Active** ticked. See [Set up route zones](set-up-route-zones.md) | An active zone has a boundary and a weekday |
| 2 | **Check the map key** | Ask your administrator to set `google_maps_api_key` in the site config and to enable billing on the Google Cloud project | A key is set (the key is never shown) |
| 3 | **Add the company phone and WhatsApp** | Fill in **Phone No** and **WhatsApp number** on your Company | The default Company has both |
| 4 | **Set the area prices** | Filter **Item Price** on **Standard Selling** and give each slice item a price in its own unit | Every item in **Rates by size** has a price valid today |
| 5 | **Check the area rate limits and minimums** | In **Evergro Portal Settings**, check **Rates by size** and **Weekly minimum per visit** | The table has rows and the minimum is above 0 |
| 6 | **Check the packages** | Check the three **Product Bundles** of the packages. See [Price packages and offer questions](price-packages-and-offer-questions.md) | Three bundles have a parent item in **Offer Packages** |
| 7 | **Price the add-ons** | Filter **Item** on **Item Group** Offer Add-ons and give each a Standard Selling price | Every enabled add-on has a price in its stock unit |
| 8 | **Write your offer questions** | Fill the **Questions** of a Campaign for new clients. See [Run a campaign offer](run-a-campaign-offer.md) | A running Campaign for new clients has questions |
| 9 | **Choose who follows up** | Set **Quote follow-up agent** and **Standard visit item group** in **Evergro Portal Settings** | Both are set |
| 10 | **Set the crew and the target rate** | Make an **Employee Group** for each crew, set it as **Crew** on every active zone, and set **Default target rate per man-hour** on the Company | Every active zone has a crew and the Company has a rate |
| 11 | **Set customer defaults** | On the Company set **Default Payment Terms Template** (Due on Receipt) and **Default Selling Terms** (Standard Quotation Terms); on Customer Group **Residential** set the payment terms and **Default Price List** (Standard Selling); set **Default Territory** (South Africa) in **Selling Settings**, tick **Automatically Fetch Payment Terms from Order** in **Accounts Settings**, and set **Weed control rate per m² of paving** in **Evergro Portal Settings**. A migrate fills the empty ones for you | All of them are set, the territory is not All Territories, and **Standard Invoice Terms** exist |
| 12 | **Invite your customers** | Invite customers from the **Portal Rollout** report. See [Invite customers to the portal](invite-customers-to-the-portal.md) | One customer has a portal login |

<img src="../images/guides/evergro-setup-guide-desk-light.webp" alt="The Evergro workspace in Desk: the Set up Evergro guide with twelve steps, Set customer defaults ticked and selected, its text listing the payment terms, selling terms, Residential price list, territory, fetched payment terms, invoice terms and weed control rate it checks, with an Open the company button; Price the add-ons, Choose who follows up and Set the crew and the target rate still open; under it Your shortcuts (Route Zone, Campaign, Service Visit, Subscription, Portal Rollout, Waitlist by area)">

## 3. How a step ticks

A step ticks from the data, not from a click: opening a step's screen does not tick it, saving the record that fills it does. The guide checks every step after each `bench migrate`, every night, and each time a Route Zone, Company, Item, Item Price, Product Bundle, Campaign, Customer, Customer Group, Terms and Conditions, **Selling Settings**, **Accounts Settings** or **Evergro Portal Settings** is saved or deleted. A step whose data goes away (a zone deleted, a price expired) is unticked again, and the guide comes back. When every step is ticked the guide hides itself. **Skip** hides a step you do not need; it does not tick it.

> **Note:** after a click on a step's button the guide may show the step ticked until you reload the page. The reload shows the real state.

## 4. If it does not work

| You see | Reason | What to do |
| :--- | :--- | :--- |
| No guide on the workspace | Every step is ticked, you are on a phone, or System Settings **Enable Onboarding** is off | Nothing to do, use a computer, or tick **Enable Onboarding** |
| "No permission for Page" after a step's button | Your role may not open that list (a Sales Manager cannot open Item Price) | Ask a System Manager |
| A step stays open after you saved | The data is not complete yet (for example one slice still has no price) | Read the step's "This step ticks when" line |

## 5. Related pages

- [Set up route zones](set-up-route-zones.md)
- [Cap what Google Maps can cost](cap-google-maps-spending.md)
- [Price packages and offer questions](price-packages-and-offer-questions.md)
- [Where to find it](where-to-find-it.md)
