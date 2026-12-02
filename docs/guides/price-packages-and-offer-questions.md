---
title: Price the packages and write an offer's questions
---
How the three packages are priced from the Price List and the slice limits in Evergro Portal Settings, and how staff change the rates, the add-ons and a Campaign's questions in Desk. Nothing here needs a developer.

## 1. What is in each package

| Package | Contains | Measured on the map |
| :--- | :--- | :--- |
| **Essential** | Mowing and edging, hard surface blowing, green waste up to 200 kg a visit | Grass, paving |
| **Standard** | Essential, garden bed turning and weed control of the beds | Grass, paving, garden beds |
| **Premium** | Standard, GreenCare (fertiliser and aeration), 50% off the fee of your birthday month after 6 months with us, and free labour for over-seeding, lawn dressing and mulching when you buy the materials from Evergro | Grass, paving, garden beds |

Each package comes weekly (4 visits a month) or fortnightly (2 visits a month). The packages are standard **Product Bundle** records (Desk > **Product Bundle**), so the contents are the items listed in each one.

## 2. How the price is worked out

A rate applies only to the part of the area inside its slice, like tax brackets. The slice limits are rows in **Evergro Portal Settings** under **Sliced rates**. The money is not there: each slice is an Item, and its rate is the **Item Price** of that Item in the **Standard Selling** price list that is valid today.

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

1. Open Desk > **Price List** > **Standard Selling** and click **Item Price**, or open Desk > **Item Price** and filter on the item, for example `SVC-LAWN-MED`.
2. Change **Rate** (rand per m², VAT exclusive). For GreenCare, the Item Price is the whole monthly price for that lawn size.
3. To change a slice's size, open **Evergro Portal Settings**, section **Sliced rates**, and change **From m²** and **To m²** (0 means no limit). Slices of one measure should touch: 0 to 200, then 200 to 600. A row has no money, only the limits.

## 3a. Add a dated increase (for example 1 March)

1. Open the Item Price of the item. Fill **Valid From** with its start date and **Valid Upto** with the day before the increase (28 February). Save.
2. Add a new Item Price for the same item and the Standard Selling list with the new **Rate**, **Valid From** the day of the increase (1 March) and no **Valid Upto**. Save.
3. The price used each day is the one that is valid that day, so nothing needs changing on 1 March. ERPNext refuses two prices that overlap, which is why the old one must end first.

A slice whose item has no valid Item Price on the day makes the package "we quote this one" instead of showing a wrong price. Every offer plan line is one slice item with its m², which an invoice can show.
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

Make the questions read like a chat, not a form. Ask about the household and the garden, never "what do you want from a menu". Four more fields on the row make it feel human:

- **Line before the question** (on the first row of a question): a short human line, for example "Let's start with the fun part."
- **Image beside the question (desktop)**: a picture that backs the question up, such as a real crew photo or a before and after. With none, the Campaign's **Hero image** is used, and with none of those the desktop shows three promises (photos after every visit, insured crew, no contract).
- **Reply after this answer**: a friendly line shown for a moment after the visitor picks it.
- **Why we suggest it**: shown on the plan step as "Why we suggest this", for example "You have a dog, so we added the weekly poop scoop." Fill it on every answer that moves a package or add-on.

Write the **Why we ask** line on the first row of a question too. Everything the visitor answers is saved in the lead's note, so the crew reads the same story.

4. In **Deals**, add a row to show a deal. **Only when answered** (for example `goal:green`) shows it only for that answer.
5. Save. A wrong item or value is refused with the row number.

## 6. The standard page

An ended, not started, draft or unknown offer address no longer shows "ended". The visitor lands on `/offer/standard`, the page of the Campaign **Standard prices** (the server and the browser both do it, so a link never leaks which offers exist). Staff own it in Desk like any Campaign: **Headline**, **Offer text**, **Call to action**, **Hero image** and the full **Terms** (the business's general terms, with no promotion rules). It shows no reward badge and no dates, and has no deals. The seeded terms are a draft for lawyer review.

![The standard page on a phone, with the real logo, the headline Your lawn, priced, the three packages and one button](../images/guides/offer-standard-phone-light.webp)

![The standard page on a laptop, with the packages beside the text](../images/guides/offer-standard-laptop-light.webp)

## 7. The questions on a phone and a laptop

![A question on a laptop: the question and four big answers on the left, the promises on the right, a friendly reply under the answers](../images/guides/offer-question-desktop-light.webp)

![A question on a phone, with a short line before it, the answers, a reply and why we ask](../images/guides/offer-question-phone-light.webp)

![The address step on a laptop with street, suburb, city and a 4 digit postal code](../images/guides/offer-address-desktop-light.webp)

## 8. Related pages

- [Run a campaign offer](run-a-campaign-offer.md)
- [Set up route zones](set-up-route-zones.md)
- [Set up a property](set-up-a-property.md)

## 9. How the steps behave

Every step from the address on uses one shell: Back, one slim progress bar for the whole journey (it moves with each answer), and Close. The page never scrolls. A step that is really long (the plan and the details with their terms) scrolls only inside its own area. After every choice the visitor sees a reply or "Got it" for about a second, and a spinner shows for at least a moment while the price or the request is worked out. Nothing jumps ahead before it has been seen.

![The plan step on a phone with the one progress bar, the Essential package and a Continue button that stays at the bottom](../images/guides/offer-plan-phone-light.webp)

On the measure step, a mouse clicks each corner of the lawn and shows a dotted line from the last corner to the cursor, and a dotted closing line back to the first corner from three points. **Move pin** then means "click the new pin position". On a touch screen a crosshair sits in the middle of the map, you move the map under it and tap **Add point**; while the pin is being moved the crosshair is hidden and the pin sits in the middle of the map until you tap **Done**.

## 10. Measuring is locked once verified

When **Verified by staff** is ticked on an Address, nobody can change the lawn, paving or beds or their shapes: not the customer, and not staff in Desk (the fields are read only and the server refuses the save). To change them, a staff member unticks **Verified by staff** and saves, then the customer or staff edit, and staff tick it again. While it is ticked, the Address form still shows the drawing read only, with its totals and the search (see [Set up a property](set-up-a-property.md#6-see-a-verified-drawing)).
