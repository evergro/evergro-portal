---
title: Price the packages and write an offer's questions
---
How the three packages are priced from the Price List and the slice limits in Evergro Portal Settings, and how staff change the rates, the add-ons and a Campaign's questions in Desk. Nothing here needs a developer.

## 1. What is in each package

| Package | Contains | Measured on the map |
| :--- | :--- | :--- |
| **Essential** | Mowing and edging, hard surface blowing, green waste up to 200 kg a visit | Grass, paving |
| **Standard** | Essential, flower bed maintenance (turning and weeding the garden beds) and hard surface weed control | Grass, paving, garden beds |
| **Premium** | Standard, GreenCare (fertilization and lawn weed control only), 50% off the fee of your birthday month after 6 months with us, and free labour for over-seeding, lawn dressing and mulching when you buy the materials from Evergro | Grass, paving, garden beds |

Each package comes weekly (4 visits a month) or biweekly, every 2 weeks (2 visits a month). The customer reads the name **Standard Yard Maintenance - Weekly** or **Standard Yard Maintenance - Biweekly** on the plan page, the quote, the sign-up and the subscription's plan. The packages are standard **Product Bundle** records (Desk > **Product Bundle**), so the contents are the items listed in each one, and the plan page prints them in this order: the measured work, the benefits, then GreenCare. Hard surface weed control is the Item `BEN-HARD-SURFACE-WEED`, a benefit with no price of its own.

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

All prices are in rand and no VAT is added, because Evergro is not VAT registered. A lawn over 1,200 m² has no GreenCare price, so Premium is quoted by hand. The price for a visit is never below the minimum call-out (R100).

Worked example, a 700 m² lawn, 150 m² of paving and 80 m² of garden beds, weekly:

| Line | Working | Per visit |
| :--- | :--- | :--- |
| Lawn, first 200 m² | 200 x R0.80 | R160.00 |
| Lawn, next 400 m² | 400 x R0.55 | R220.00 |
| Lawn, last 100 m² | 100 x R0.40 | R40.00 |
| Paving | 150 x R0.10 | R15.00 |
| **Essential** | | **R435.00**, so R1,740.00 a month |
| Beds | 80 x R0.55 | R44.00 |
| **Premium** | Essential, the beds (R176 a month) and GreenCare for 600 to 1,200 m² (R540 a month) | **R2,456.00** a month |
| **Standard** | Essential plus 70% of the gap up to Premium: R1,740 + 0.70 x (R2,456 - R1,740) | **R2,241.20** a month |

**Standard is not priced from its own rates.** It costs the Essential month plus **Standard price, % of the way from Essential to Premium** (Evergro Portal Settings, Area pricing, 70 by default, between 1 and 99) of the gap up to the Premium month, for the same property and frequency: 50 is the midpoint, 70 sits nearer Premium. The setting changes new offers and quotes only. A quote bills Standard as Essential's lawn and paving lines plus a top-up line on `CHG-CALLOUT` (R0.01 a unit), so every subscription row is still a plan read from the price list. When Premium is quoted by hand (a lawn over 1,200 m²), Standard is measured to Premium with the biggest GreenCare size. Standard never asks for garden beds: it is offered at its own price whether or not beds were drawn.

A biweekly visit costs the weekly price per visit times the **Fortnightly uplift** (30% on production), and there are 2 visits a month instead of 4. The uplift is billed in the same top-up line, so a Biweekly plan can be signed up and quoted like a weekly one.

### Existing subscribers

A subscription that already bills keeps its price. It bills its own Subscription Plan rows, and each row reads the Item Price valid on the invoice day. Spec 060 adds no Item Price, changes no rate and no plan row, and renames only a package plan that no Subscription uses. Production's 28 live subscriptions were read on 2026-12-07: all use hand-made plans.

### The birthday month (Premium)

The 50% birthday discount is applied by the portal on the subscription invoice, not by a Pricing Rule: the invoice whose period starts in the month of the customer's birthday gets `Discount (%)` 50 on its visit lines (items in the **Referral item group** of Evergro Portal Settings, **Maintenance Services**, plus `SVC-BEDS` and `CHG-CALLOUT`). It needs the `PKG-PREMIUM` line, a start date at least six months before that period, no invoice in those six months paid later than the **Pause Service After (Days Overdue)** of the Paystack Gateway Setting (14 days by default), and a birthday on the customer's first portal login. GreenCare and add-ons keep their price; a referral discount still applies to what is left.

## 3. Change a rate

1. Open Desk > **Price List** > **Standard Selling** and click **Item Price**, or open Desk > **Item Price** and filter on the item, for example `SVC-LAWN-MED`.
2. Change **Rate** (rand per m²; no VAT is added). For GreenCare, the Item Price is the whole monthly price for that lawn size.
3. To change a slice's size, open **Evergro Portal Settings**, section **Sliced rates**, and change **From m²** and **To m²** (0 means no limit). Slices of one measure should touch: 0 to 200, then 200 to 600. A row has no money, only the limits.

## 3a. Add a dated increase (for example 1 March)

To raise everything by a percent, use a [Price Increase](raise-prices.md): it also changes what running customers pay. The steps here change one rate, for new offers and quotes only.

1. Open the Item Price of the item. Fill **Valid From** with its start date and **Valid Upto** with the day before the increase (28 February). Save.
2. Add a new Item Price for the same item and the Standard Selling list with the new **Rate**, **Valid From** the day of the increase (1 March) and no **Valid Upto**. Save.
3. The price used each day is the one that is valid that day, so nothing needs changing on 1 March. ERPNext refuses two prices that overlap, which is why the old one must end first.

A slice whose item has no valid Item Price on the day makes the package "we quote this one" instead of showing a wrong price. Every offer plan line is one slice item with its m², which an invoice can show.
4. Save. The next visitor sees the new prices.

The **Pricing method** must be **Sliced per m²**. The minimum for a visit is the **Item Price** of `RULE-MIN-VISIT-WEEKLY` and `RULE-MIN-VISIT-BIWEEKLY`. The two **minimum per visit** fields in the settings are used only on a site where those Items have no price, and refuse a change after that.

> Note: the old fields **Weekly rate per m²** and **Fortnightly rate per m²** only work when the method is **Per m²**. They do not change the offer packages.

## 4. Add-ons and their prices

An add-on is an **Item** in the item group **Offer Add-ons**. Its price is an **Item Price** on the **Standard Selling** price list, read in the item's own unit (its **Default Unit of Measure**): an item in **Month** is a price a month, any other unit a once-off price (the clean-up, in Nos, shows "R650 once-off"). An add-on with no price in its unit shows "We confirm the price". Each add-on shows a short **what we do** under its name on the plan page and the quote page. It is the Item's **Description**, cut to two plain sentences, so edit the Description of the Item to change it. The patch fills a description only where it is empty or only repeats the name.

**Pavement weed control and hedge trim are no longer offered** (spec 060): the packages include the weed control, and the hedge trim is off for now. Their Items (`SRV-PAVE-WEED-ADDON`, `SVC-EDGE`) stay enabled and in **Offer Add-ons** on purpose. ERPNext refuses to invoice a disabled Item, and seven production subscriptions bill the weed control add-on; the offer simply does not list them (`RETIRED_ADD_ONS` in `offer_catalogue.py`). One add-on is priced for the property drawn (spec 045):

- **Standard yard clean up** (`SRV-CLEANUP`): once-off, **Clean-up, % of the weekly Premium month** (Evergro Portal Settings, Area pricing, 75%) of what Premium costs this property every week for a month, GreenCare included, in whole rand. Set the share to 0 to sell it at its Item Price. A quote staff make by hand without a drawing uses the Item Price. The total beside **Continue** is what the card pays each month: the chosen package and the ticked monthly add-ons. Once-off work such as the clean-up is shown apart, as **Once-off on your first visit**.

1. To add an add-on, create the Item and set its **Item Group** to **Offer Add-ons**.
2. Open Desk > **Item Price**, add a row for the item on **Standard Selling**.

Seeded add-ons: weekly dog poop scoop R250, weekly pool surface skim R250, both R400 and standard yard clean up R650 (its price without a drawing).

> Warning: on production the add-on items already exist in another item group. Set their **Item Group** to **Offer Add-ons** by hand, and the patch will not move them for you.

## 5. Add a question to a Campaign

1. Open Desk > **Campaign** > the offer, section **Questions and deals**. Share the offer's **Page address** (a long random token) only in your own emails and adverts.
2. In **Questions**, add one row for each answer of a question. Rows with the same **Question key** are one question; type the same **Question** text on each, and a short **Answer key** and **Answer** on each row.
3. Choose the **Effect** of the answer:

| Effect | Effect value | What it does |
| :--- | :--- | :--- |
| Nothing | empty | Only recorded |
| Suggest package | `PKG-ESSENTIAL`, `PKG-STANDARD` or `PKG-PREMIUM` | A vote for that package (see below) |
| Add add-on | An item in **Offer Add-ons** (not one of the retired weed control or hedge trim items) | The add-on is switched on |
| Set frequency | `Weekly` or `Fortnightly` | Prices show for that frequency |

No question asks whether the visitor has paving or garden beds: every visitor can draw grass, paving and garden beds on the map, and only what they draw is priced. The old effect **Ask to measure** is gone; a migrate turned any row that used it into **Nothing**.

Make the questions read like a chat, not a form. Ask about the household and the garden, never "what do you want from a menu". An answer should say what it means in the visitor's words: **Always sharp** sets weekly, **A little growth is fine** sets fortnightly, and no answer says "every week". There is no hint line under an answer; the plan explains each package. Four more fields on the row make it feel human:

- **Line before the question** (on the first row of a question): a short human line, for example "Let's start with the fun part."
- **Image beside the question (desktop)**: a picture that backs the question up, such as a real crew photo or a before and after. Set it on any row of the question. With none, the portal's default picture for the question's key is used (lawn for goal, look and frequency; garden beds for bother, beds and wow; a dog for home and dog; a pool for pool; long grass for lastcut). These live in `portal/public/images/questions/` and a real photo with the same name replaces one. Any other key shows three promises (photos after every visit, insured crew, cancel with 4 weeks' notice). The hero image is never repeated here.
- **Reply after this answer**: a friendly line shown for a moment after the visitor picks it.
- **Why we suggest it**: shown on the plan step inside the recommended package under **Why we recommend it**, for example "You have a dog, so we added the weekly poop scoop." Fill it on every answer that suggests a package, adds an add-on or sets the frequency. A reason shows only when its answer shaped the plan: a vote for a package that was not recommended says nothing. At most four reasons show, in question order.

Write the **Why we ask** line on the first row of a question too. Everything the visitor answers is saved in the lead's note, so the crew reads the same story.

### How the recommended package is chosen

1. The **floor** is the cheapest package that prices everything the visitor drew. Drawn garden beds need a package with `SVC-BEDS` in its Product Bundle, so Standard.
2. Each **Suggest package** answer votes, and the fullest voted package wins. A vote is skipped when the package adds nothing for this drawing: an item priced from an area nobody drew adds nothing by itself.
3. The recommendation is the larger of the floor and the vote. When the floor decided, its reason comes first, for example "You drew 80 m² of garden beds, so Standard looks after them."

The price page looks like a quote: a dark green block at the top, then a switch, three pills and one panel (spec 060).

- **The switch** says **Weekly, every week** or **Biweekly, every 2 weeks**. It prices the plan again on the spot with the same uplift setting the question about the lawn uses, and keeps the package the visitor chose. The choice goes to the sign-up and the quote like the question's answer.
- **The pills** are Essential, Standard and Premium with each month's price. The recommended one has a small **Recommended** badge and is chosen when the page opens. A tap on a pill chooses it and shows it in full in the panel: its name and price, **Added in Standard** (what it adds to the one below), **Everything in Essential**, and for the recommended one **Why we recommend it**. The address keeps the choice (`?plan=standard`), so a refresh stays on it. The pills work with the arrow keys, Home and End.
- **Your plan** stays on the right on a laptop with the package, the add-ons, the deals, the total and **Continue**. On a phone the total and **Continue** stay at the bottom of the screen.
- **Add-ons** show their name, what we do in a sentence or two, and their price.

The seeded questions of **Spring special** and **Standard prices** are eight: what the garden is for, who looks after it today, when it was last cut, what bothers you most, a dog or a pool, how you like the lawn between visits, how the team gets in, and what would make you smile. A migrate rewrites them only while a campaign still has an untouched earlier seeded set, so your own edits are never overwritten.

4. In **Deals**, add a row to show a deal. **Only when answered** (for example `goal:green`) shows it only for that answer.
5. Save. A wrong item or value is refused with the row number.

## 6. The standard page

An ended, not started, draft or unknown offer address no longer shows "ended". The visitor lands on `/offer/standard`, the page of the Campaign **Standard prices** (the server and the browser both do it, so a link never leaks which offers exist). Staff own it in Desk like any Campaign: **Headline**, **Offer text**, **Call to action**, **Hero image** and the full **Terms** (the business's general terms, with no promotion rules). It shows no reward badge and no dates, and has no deals. The seeded terms are a draft for lawyer review.

![The standard page on a phone, with the real logo, the headline Your lawn, priced, the three packages and one button](../images/guides/offer-standard-phone-light.webp)

![The standard page on a laptop, with the packages beside the text](../images/guides/offer-standard-laptop-light.webp)

## 7. The questions on a phone and a laptop

![A question on a laptop: Let's start with the fun part, What do you mostly use your garden for?, four answers with The kids play on it chosen, the reply Lovely. We'll keep it soft and tidy for them, why we ask, and on the right the default lawn picture of a yellow mower on a striped lawn](../images/guides/offer-question-desktop-light.webp)

![The same question on a phone: the line before it, the question, four answers without hint lines, the reply and why we ask](../images/guides/offer-question-phone-light.webp)

![The price page on a laptop: a dark green block saying Your weekly plan and We recommend Standard, the Weekly and Biweekly switch, the pills Essential, Standard (marked Recommended and chosen) and Premium with their monthly prices, the Standard Yard Maintenance - Weekly panel with what Standard adds to Essential and what it keeps, and on the right Your plan with the package, Each month and Continue](../images/guides/offer-plan-recommended-laptop-light.webp)

![The price page on a phone: the dark green block, the Weekly and Biweekly switch, three pills in one row with Standard marked Recommended, then the Standard panel with its price, the two things it adds to Essential and the three it keeps, and the add-ons with a sentence on what we do](../images/guides/offer-plan-recommended-phone-light.webp)

![The Premium pill chosen on a phone: the panel names Premium Yard Maintenance - Weekly, shows R2 442,40 a month, what Premium adds to Standard (GreenCare: fertilization and lawn weed control, the birthday-month discount and the free labour) and everything it keeps from Standard](../images/guides/offer-plan-premium-phone-light.webp)

![The Biweekly switch on a laptop: the plan page says Your biweekly plan, and every price on the pills and in the panel is the biweekly price](../images/guides/offer-plan-biweekly-laptop-light.webp)

![The address step on a laptop: 12 Main Road typed in Street address and five South African suggestions under it, the first 12 Main Road, Melville, Johannesburg, South Africa](../images/guides/offer-address-desktop-light.webp)

![The address step on a phone before typing: Street address, Suburb, City and Postal code with the examples 14 Watervalspruit Street, Sky City, Alberton and 1449](../images/guides/offer-address-phone-light.webp)

## 8. Related pages

- [Run a campaign offer](run-a-campaign-offer.md)
- [Set up route zones](set-up-route-zones.md)
- [Set up a property](set-up-a-property.md)

## 9. How the steps behave

Every step from the address on uses one shell: Back, one slim progress bar and Close. The bar counts only the steps before the price: the address, each of the Campaign's questions, the drawing and the details. Each one moves it the same amount and the last is nearly full, so more questions mean smaller moves. The price page and every screen after it have no bar. These steps never scroll; a step that is really long (the details with their terms) scrolls only inside its own area. The price page scrolls like any page. After every choice the visitor sees a reply or "Got it" for about a second, and a spinner shows for at least a moment while the price or the request is worked out. Nothing jumps ahead before it has been seen.

On the address step, typing three or more letters in **Street address** lists up to five South African addresses from Google. Tapping one fills Street address, Suburb, City and Postal code, and the measure map then opens on that house. Every field can still be changed, and the postal code must still be 4 digits. When Google does not answer (no key, or Places API (New) not enabled on the key), no list shows and the visitor types the address as before (spec 047).

On the measure step, a mouse clicks each corner of the lawn and shows a dotted line from the last corner to the cursor, and a dotted closing line back to the first corner from three points. **Move pin** then means "click the new pin position". On a touch screen a crosshair sits in the middle of the map, you move the map under it and tap **Add point**; while the pin is being moved the crosshair is hidden and the pin sits in the middle of the map until you tap **Done**.

## 10. Measuring is locked once verified

When **Verified by staff** is ticked on an Address, nobody can change the lawn, paving or beds or their shapes: not the customer, and not staff in Desk (the fields are read only and the server refuses the save). To change them, a staff member unticks **Verified by staff** and saves, then the customer or staff edit, and staff tick it again. While it is ticked, the Address form still shows the drawing read only, with its totals and the search (see [Set up a property](set-up-a-property.md#6-see-a-verified-drawing)).
