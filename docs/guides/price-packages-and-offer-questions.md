---
title: Price the packages and write an offer's questions
---
How the three packages are priced from the rates in Evergro Portal Settings, and how staff change the rates, the add-ons and a Campaign's questions in Desk. Nothing here needs a developer.

## 1. What is in each package

| Package | Contains | Measured on the map |
| :--- | :--- | :--- |
| **Essential** | Mowing and edging, hard surface blowing, green waste up to 200 kg a visit | Grass, paving |
| **Standard** | Essential, garden bed turning and weed control of the beds | Grass, paving, garden beds |
| **Premium** | Standard, GreenCare (fertiliser and aeration), 50% off the fee of your birthday month after 6 months with us, and free labour for over-seeding, lawn dressing and mulching when you buy the materials from Evergro | Grass, paving, garden beds |

Each package comes weekly (4 visits a month) or fortnightly (2 visits a month). The packages are standard **Product Bundle** records (Desk > **Product Bundle**), so the contents are the items listed in each one.

## 2. How the price is worked out

A rate applies only to the part of the area inside its slice, like tax brackets. The slices are rows in **Evergro Portal Settings** under **Sliced rates**.

| Measured area | Slice | Rate |
| :--- | :--- | :--- |
| Lawn | 0 to 200 m² | R0.80 per m² |
| Lawn | 200 to 600 m² | R0.55 per m² |
| Lawn | 600 to 1,200 m² | R0.40 per m² |
| Lawn | over 1,200 m² | R0.30 per m² |
| Paving | all | R0.10 per m² |
| Garden beds | all | R0.55 per m² |
| Hedge | all | R1.20 per m² |
| GreenCare (flat, a month) | lawn 0 to 200 m² | R180 |
| GreenCare (flat, a month) | lawn 200 to 600 m² | R330 |
| GreenCare (flat, a month) | lawn 600 to 1,200 m² | R540 |

All prices are VAT exclusive. A lawn over 1,200 m² has no GreenCare price, so Premium is quoted by hand. The price for a visit is never below the minimum call-out (R250).

Worked example, a 700 m² lawn, 150 m² of paving and 80 m² of garden beds, weekly:

| Line | Working | Per visit |
| :--- | :--- | :--- |
| Lawn, first 200 m² | 200 x R0.80 | R160.00 |
| Lawn, next 400 m² | 400 x R0.55 | R220.00 |
| Lawn, last 100 m² | 100 x R0.40 | R40.00 |
| Paving | 150 x R0.10 | R15.00 |
| **Essential** | | **R435.00**, so R1,740.00 a month |
| Beds | 80 x R0.55 | R44.00 |
| **Standard** | | **R479.00**, so R1,916.00 a month |
| **Premium** | Standard plus GreenCare for 600 to 1,200 m² (R540 a month) | **R2,456.00** a month |

A fortnightly visit costs the weekly price per visit times the **Fortnightly uplift** (0% until you set it), and there are 2 visits a month instead of 4.

## 3. Change a rate

1. Open Desk > **Evergro Portal Settings** (`/app/evergro-portal-settings`), section **Sliced rates**.
2. Change the **Rate** of a row, or its **From m²** and **To m²** (0 means no limit). Slices of one measure should touch: 0 to 200, then 200 to 600.
3. For a flat monthly price (GreenCare), tick **Flat monthly price**: the rate is then the whole monthly price for a lawn from **From m²** up to **To m²**.
4. Save. The next visitor sees the new prices.

The **Pricing method** must be **Sliced per m²**. **Minimum per visit** is the R250 call-out.

> Note: the old fields **Weekly rate per m²** and **Fortnightly rate per m²** only work when the method is **Per m²**. They do not change the offer packages.

## 4. Add-ons and their prices

An add-on is an **Item** in the item group **Offer Add-ons**. Its price is an **Item Price** on the **Standard Selling** price list, a rand amount a month (the once-off clean-up is charged once). An add-on with no price shows "We confirm the price".

1. To add an add-on, create the Item and set its **Item Group** to **Offer Add-ons**.
2. Open Desk > **Item Price**, add a row for the item on **Standard Selling**.

Seeded add-ons: weekly dog poop scoop R250, weekly pool surface skim R250, both R400, pavement weed control R60 a month, standard yard clean up R650, hedge trim (R1.20 per m², confirmed by the office).

> Warning: on production the add-on items already exist in another item group. Set their **Item Group** to **Offer Add-ons** by hand, and the patch will not move them for you.

## 5. Add a question to a Campaign

1. Open Desk > **Campaign** > the offer, section **Questions and deals**. Share the offer's **Page address** (a long random token) only in your own emails and adverts.
2. In **Questions**, add one row for each answer of a question. Rows with the same **Question key** are one question; type the same **Question** text on each, and a short **Answer key** and **Answer** on each row.
3. Choose the **Effect** of the answer:

| Effect | Effect value | What it does |
| :--- | :--- | :--- |
| Nothing | empty | Only recorded |
| Suggest package | `PKG-ESSENTIAL`, `PKG-STANDARD` or `PKG-PREMIUM` | The fullest suggested package is marked Recommended |
| Add add-on | An item in **Offer Add-ons** | The add-on is switched on |
| Set frequency | `Weekly` or `Fortnightly` | Prices show for that frequency |
| Ask to measure | `grass`, `paving` or `beds` | The visitor is asked to draw that area |

4. In **Deals**, add a row to show a deal. **Only when answered** (for example `goal:green`) shows it only for that answer.
5. Save. A wrong item or value is refused with the row number.

## 6. The ended-offer page

A visitor on an ended or unknown offer address sees "This offer has ended" with the button **Get your price without the offer**. It opens the same questions under the reserved address `standard`, which uses the Campaign **Standard prices**: no deals, no reward, no coupon. Edit its questions like any Campaign. Do not give it a reward or deals.

## 7. Related pages

- [Run a campaign offer](run-a-campaign-offer.md)
- [Set up route zones](set-up-route-zones.md)
- [Set up a property](set-up-a-property.md)
