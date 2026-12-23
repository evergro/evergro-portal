# Plan pills: Essential, Standard and Premium side by side

Date: 2026-12-07
Status: **Done** (2026-12-07): squash merged into `main` and deployed.

## Problem

On the offer's price page only the recommended package shows its work in full on a phone, so a customer cannot read what Standard or Premium give. The packages are not named like the yard maintenance we sell, Standard is priced from per m² rates that do not sit between Essential and Premium, GreenCare is described as fertiliser *and aeration*, and two add-ons (pavement weed control, hedge and brush trim) cover work that belongs in a package.

## Goal

A customer opens `/offer/<campaign>/plan`, sees three pills (Essential, Standard, Premium) with the recommended one marked and selected, taps a pill to read that package in full, switches between Weekly and Biweekly with every price on the page following, and continues with the package named `<Essential|Standard|Premium> Yard Maintenance - <Weekly|Biweekly>`. The remaining add-ons say in plain words what we do. Nobody who already subscribes is billed a cent differently.

## Decisions

The owner's request of 2026-12-07 is the source. Everything marked **assumed** was not said and is listed in the open questions.

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Package name | `<Essential\|Standard\|Premium> Yard Maintenance - <Weekly\|Biweekly>`. One function builds it (`offer_pricing.get_package_name`), used by the offer, the quote line, the sign-up result, the portal's plan label and new Subscription Plans. Item names stay `Essential`, `Standard`, `Premium` and the item codes do not change. Assumed |
| 2 | Words for the frequency | The data value stays `Fortnightly`. The page says **Biweekly**, with "every 2 weeks" beside it in the switch. Assumed |
| 3 | Existing Subscription Plans | A plan that no Subscription uses is renamed by a patch to the new name; a plan a subscription uses keeps its name. New plans get the new name. No Subscription, Invoice or Quotation is rewritten. Assumed |
| 4 | Pills | Three pills at the top of the packages, `role="tablist"`. The recommended pill carries a small "Recommended" badge and is selected on arrival. A tap selects the package and shows it in full in the panel below: price, name, what is measured, every included item, and what it adds to the pill before it. The chosen package is the selected one: there is no second step. The choice is kept in the address as `?plan=standard`, so a refresh keeps it. Assumed |
| 5 | Layout | The right-hand sticky summary on a laptop and the bottom bar on a phone stay as in spec 052. The three cards are replaced by the pills and one panel. Everything scrolls inside the page; no new fixed height |
| 6 | Contents live in data | A package's work is its Product Bundle. Essential: mowing and edging, hard surface blowing, green waste up to 200 kg a visit. Standard: Essential, plus **Flower bed maintenance** (turning and weeding the garden beds) and **Hard surface weed control**. Premium: Standard, plus **fertilization and lawn weed control** (the GreenCare monthly item), the birthday-month discount and the free labour when materials are bought from us (owner-approved earlier). The page reads the bundle and prints it |
| 7 | New items | `BEN-HARD-SURFACE-WEED` ("Hard surface weed control") is a new benefit Item in the Standard bundle, the same kind as `BEN-BIRTHDAY`. No standard Item already means "weed control the package includes". Pavement Weed Control keeps its own items |
| 8 | GreenCare | Is only fertilization and lawn weed control. Its three Items are renamed "GreenCare: fertilization and lawn weed control" (with the size for medium and large), the visit task becomes "Lawn fertilization and weed control", the old "aeration" and "large lawn, fertiliser and aeration" wording goes from the offer, the quote, the docs and the guides. The patch changes only a name or task that still has the old text |
| 9 | Frequency switch | A Weekly \| Biweekly switch above the panel. It asks the server for the quote again with the chosen frequency: the same call and the same `fortnightly_uplift_percent` logic that the "Look" question and "Every week instead" already use. The package choice is kept. The frequency is stored in the same place as the question's answer, so sign-up, the quote and the subscription take it as today |
| 10 | Standard price | `Standard = Essential + P% of (Premium - Essential)` for the same property and frequency, where P is the new setting `standard_price_position_percent` (Percent, default 65, between 1 and 99 or the settings do not save). Rounded as every package: a visit to the cent, a month is the visits times it. Closer to Premium and not the midpoint, as the owner asked |
| 11 | How Standard bills | The quote's lines for Standard are the package line, the lawn and paving slices at their rates, and a top-up line in cents on `CHG-CALLOUT` that brings the visit to Standard's price. The existing call-out top-up already works like this. Standard no longer bills a garden-bed slice line. The top-up carries the fortnightly uplift too, so the lines add up for Biweekly. This **removes** the "A fortnightly uplift is set, and the quote has no line for it" refusal: with the uplift at 30 on dev and production, Biweekly could not be signed up before |
| 12 | Premium is quoted by hand | When Premium has no price for the lawn (it is over 1,200 m²) Standard falls back to the old slice price, so it is not suddenly "quote only". Assumed |
| 13 | Existing subscribers | They are billed by their Subscription Plans and the Item Prices read at invoice time. This spec adds no Item Price, changes no rate, no plan interval and no plan row of any Subscription. Production read on 2026-12-07 (read only): 28 live subscriptions, all on hand-made plans (`Weekly Yard Maintenance - 800`, `Standard Weed Control Add On` and so on), none on an offer package plan. A test makes a Subscription on every kind of plan and proves that the next invoice is the same before and after the patches |
| 14 | Add-ons removed | `SRV-PAVE-WEED-ADDON` (Pavement Weed Control - Monthly Add-On) and `SVC-EDGE` (Hedge and brush trim) are taken out of what the offer lists, by code (`RETIRED_ADD_ONS`). **Changed from the plan:** the Items are not disabled. A test showed that ERPNext refuses to make a subscription's invoice for a disabled Item ("Item is disabled"), which would have stopped the next invoice of the 7 production subscriptions that bill `Standard Weed Control Add On`. The Items stay enabled and in Offer Add-ons; nothing is deleted. The "Weeds through the paving" answer used to add the add-on: it now suggests Standard. Any other `Add add-on` row that names a retired item is set to `Nothing` |
| 15 | Add-on explanations | The Item description is the one source, shown under the name on the plan page and on the quote page. A patch sets it only where it is empty (or the item's own name repeated), so staff edits stay. Production already has long numbered descriptions for the dog, pool, both and clean-up items: the page shows the description's text as one or two plain sentences |
| 16 | Visit tasks | Standard gets the tasks "Garden bed turning and weeding" and "Hard surface weed control". Premium gets "Hard surface weed control" and "Garden bed turning and weeding" too (it already gets the lawn task from GreenCare). Existing Standard and Premium subscribers get the same tasks on future visits: the work is the owner's ruling for the package, the price they pay is unchanged. Assumed |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Evergro Portal Settings` | Ours | Holds the Standard position | New field `standard_price_position_percent`. A price position of one package between two others, per property, is not an Item Price or a Pricing Rule |
| `Item` | Standard | Packages, benefits, add-ons | New record `BEN-HARD-SURFACE-WEED`; descriptions and names changed by patch; two add-ons disabled |
| `Product Bundle` | Standard | Package contents | Standard and Premium get the new child |
| `Subscription Plan` | Standard | Plans | Unused offer package plans are renamed |
| `Campaign Question` | Ours | Answers | Dangling `Add add-on` effects changed |

## Data

- Field `standard_price_position_percent` on `Evergro Portal Settings` (Percent, default 65). Listed in `specs/data-model.md`. The default is filled by the existing `fill_portal_settings_defaults` patch.
- Patches `set_package_contents_and_names` (bundles, descriptions, GreenCare names and tasks, plan names, add-on descriptions) and `retire_weed_and_hedge_add_ons` (the answer effects), each safe to run twice; the logic is in `services/package_update.py`.

## Phases

### Phase 1: the packages on the server

- Build: the setting, the Standard price, the names, the bundle and item changes, the patches, the fortnightly lines, the add-on removal and descriptions, the visit tasks.
- Check automatically: `test_offer_pricing`, `test_offer_package_names`, `test_standard_position`, `test_existing_subscribers_unchanged`, `test_plan_patches` (twice).
- Check by hand: `bench execute` prices a sample property weekly and biweekly, and Essential < Standard < Premium.

### Phase 2: pills, panel and switch

- Build: `PlanPills`, `PlanPanel`, `FrequencySwitch`, the URL choice, the add-on explanation; the old cards go.
- Check automatically: Vitest for the selection state and the switch; Playwright at 414 and 1280 px.
- Check by hand: screenshots at both widths in `docs/`.

### Phase 3: quote page, docs and the rest

- Build: names and descriptions on the quote page, the guides, the API docs, screenshots, `ARCHITECTURE.md` tree.
- Check automatically: the full backend suite once.
- Check by hand: open a quote link and see the new names.

## Tests

- Unit: Standard sits between the two, nearer to Premium, and moves with the setting; the setting refuses 0 and 100; Biweekly prices follow the uplift; the quote lines add up to the package price for every frequency; the names; the patches twice; every existing subscription's next invoice is unchanged; a Subscription with a disabled add-on item still invoices and makes visits.
- Vitest: pill selection, `?plan=`, frequency switch, recommended default.
- Playwright: the offer flow at a phone and a laptop width.

## Out of scope

Hedge pricing in any other place, once-off services, the portal's property price screen layout (it takes the new names and prices through the same service, not a new design), renaming Items or codes, changing any Item Price, and the website pages.

## Open questions

1. (assumed) The names of unused Subscription Plans change; used ones do not (Decision 3).
2. (assumed) Existing Standard and Premium subscribers get the new visit tasks (Decision 16).
3. (assumed) "Biweekly" is the customer word; stored value stays `Fortnightly` (Decision 2).
4. (assumed) Position 65 (Decision 10). Owner, 2026-12-23: 70, and Standard no longer waits for drawn garden beds; a lawn too big for GreenCare is measured to Premium with the biggest size.

## Progress

- 2026-12-07: Spec written.
- 2026-12-07: Phase 1 done. Standard is priced from the setting; names, contents, GreenCare, add-on descriptions and the two patches are in. Changes from the plan: (1) disabling the two Items breaks the next subscription invoice (ERPNext "Item is disabled"), so they stay enabled and the offer hides them in code; (2) the fortnightly refusal in `property_quotation` is gone because the top-up line carries the uplift, so Biweekly signs up; (3) a plan quote's add-on names lose " - Monthly Add-On" like the portal's plan labels; (4) the quote page reads a package line as the plan name. Existing subscribers: `test_package_update` makes a subscription on a hand-made plan and on offer package plans and proves the next invoice (items, quantity, rate) and every plan row are identical after the patches, run twice.
- 2026-12-07: Phase 2 done. Pills, panel, switch and add-on sentences on the plan page; `PlanCard` is gone; `plan.ts` holds the selection logic, tested in Vitest; Playwright covers the pills, the address, a refresh and the switch at 414 and 1280 px.
- 2026-12-07: Phase 3 done. Quote page names and add-on sentences, guide, doctypes reference, API docs, data model, README alt text, light and dark screenshots (414 and 1280 px) and the ARCHITECTURE tree. Also found and fixed: GreenCare plan names and the portal's plan label still said aeration (display only for plans in use). Full backend suite: 1111 tests, one error (`test_download_returns_the_invoice_pdf`, wkhtmltopdf, the known one). Vitest 314 passed, `vue-tsc` clean, ruff clean, Playwright `offer-flow`, `offer-sign-up`, `offer-referral`, `offer-waitlist`, `property-price`, `quote-link` pass.
