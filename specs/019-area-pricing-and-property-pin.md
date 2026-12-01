# Area pricing and the property pin

Date: 2026-12-01
Status: **Phases 1 to 4 done (2026-12-01). Phase 5 (QuoteIQ-style measuring) and Phase 6 (price per m²), owner 2026-12-01 afternoon, done.** Self-serve signup (spec 013) is later.

## Problem

Every plan is priced by hand. The owner wants narrow m² bands, each priced from the minutes the crew app measures, so a price follows the size of the lawn. Nothing records where a property is or how big its lawn is, so the crew app cannot route stops and the office cannot re-zone.

## Goal

A property (`Address`) has a map pin and a drawn lawn area in m². The area puts the property in a band. A band has a Subscription Plan for each frequency (weekly, fortnightly), and the plan holds the price. Staff fill the prices later. The portal property screen lets the customer set the pin and draw the lawn.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the pin lives | Three custom fields on `Address`: `custom_latitude`, `custom_longitude` (Float, precision 9) and `custom_lawn_area` (Float, m²). `Address` has no coordinates in standard ERPNext. The crew app (`evergro_field`) reads the same fields |
| 2 | Bands | New doctype `Lawn Area Band`: `from_area` and `to_area` in m² (`from_area` inclusive, `to_area` exclusive) and a table of plans. Bands are records staff edit, never code. No band is shipped: staff create them. A save is refused if the range is empty, overlaps another band or leaves a gap |
| 3 | Price for a band and frequency | A row of the table: `frequency` (`Weekly`, `Fortnightly`) and `plan` (Link Subscription Plan, empty until staff price it). The price is the plan's `cost`, so ERPNext's standard Subscription Plan holds the money and `custom_visits_per_month` already holds the frequency. One row for each frequency in a band. Prices are never in code |
| 4 | Which band an address is in | `Address.custom_area_band` (Link Lawn Area Band, read only), set when the Address is saved from `custom_lawn_area`. It is empty when there is no area or no band covers it, and then the office quotes by hand. The band shown is always recalculated from the area, so a changed band range reaches an address when it is next saved. A patch is not needed: no band exists yet |
| 4a | No gaps | Between the smallest and the largest band every area has a band (owner, 2026-12-01). The band doctype's `validate` checks all bands together and names the gap ("Nothing covers 150 to 200 m²."). Deleting a band that would open a gap is refused too. Below the smallest and above the largest band the office quotes by hand |
| 5 | Annual increase | A new price on 1 March is a new cost on the band's plans (spec of its own). Nothing here blocks it |
| 6 | Google Maps | The Maps JavaScript API with the `geometry` library, and the area from `google.maps.geometry.spherical.computeArea`. The drawing is our own: clicks add the corners of a polygon, because Google's Drawing library is retired. The browser key is read from the site config `google_maps_api_key` (shared with `frappe_paystack`) by `get_map_config`. It is never in the repo. The map code lives in one composable used by the property screen and, later, the promo flow |
| 7 | Who may set the pin | The customer for their own property, through `set_property_location`, with ownership checked (spec 003). Staff may also type the three fields in Desk |
| 8 | Bounds | Latitude -90 to 90, longitude -180 to 180, area above 0 and at most `max_lawn_area` (Evergro Portal Settings, 5000 m²), refused with a plain message. It stops a slipped click from pricing a farm |
| 9 | Not built here | A price shown to the customer, a Desk map editor, bulk import of pins, routes |
| 10 | Deliberate pin move (Phase 5) | A **Move pin** button, then **Done**, rather than a long-press: a long-press on a map that also pans fires by accident and shows no state. Assumed, confirm |
| 11 | Pricing method (Phase 6, owner 2026-12-01 afternoon) | **Per m²** for now, so a rate can be tuned from data. **Bands** stay in the code and are chosen by one setting, `pricing_method` (`Per m²` or `Bands`, default `Per m²`) |
| 12 | The per m² price | Per visit: grass m² × the frequency's rate, but never below the frequency's minimum per visit. Per month: per visit × visits a month. Rates and minimums are settings with no value: staff fill them. A frequency with no rate is not offered, and with no rate at all the office quotes by hand |
| 13 | Visits a month | Weekly 4, fortnightly 2, in code: it is what the words mean, and the owner's fee pays 4 visits a month (48 a year). The Subscription Plans keep their own `custom_visits_per_month`. Assumed, confirm |
| 14 | Weed control | Paving m² × `weed_control_rate_per_square_metre`, a price per treatment, shown as an add-on beside the plan and never in the plan's monthly price; no minimum. Assumed, confirm |
| 15 | The customer's card | Still no price on the property card (Decision 9: an existing customer's plan has its own price). Under Per m² the **Size band** tile is hidden, because no band prices anything. The price is shown to a new customer in the referral sign-up (spec 010 Phase 6) |

## Data

- `Address`: `custom_latitude`, `custom_longitude`, `custom_lawn_area` (editable), `custom_area_band` (read only).
- `Lawn Area Band`: autoname by `band_label` (Data, unique, for example `100 to 150 m²`), `from_area`, `to_area`, `plans` (child `Lawn Area Band Plan`: `frequency`, `plan`).
- `Evergro Portal Settings`: `max_lawn_area` (Int, 5000).
- API `get_map_config()` returns `{ apiKey }` or fails with a clear message when the key is missing. `Property` gains `latitude`, `longitude`, `lawnArea` (numbers or null) and `areaBand` (label or null). `set_property_location(property_id, latitude, longitude, lawn_area)` returns the `Property`.

## Phases

### Phase 1: bands, fields and the lookup

Build: the three doctypes and fields, `portal.services.area_pricing` with `get_band(area)`, `get_band_price(band, frequency)` and the Address `validate` hook, the setting.
Check automatically: a band with an empty range or an overlap is refused; the lower bound is inside and the upper outside; no band gives none; the band follows a changed area; a band with no plan gives no price and one with a plan gives its cost; the hook sets `custom_area_band`.
Check by hand: in Desk create two bands, open an Address, type an area and see the band fill in.

### Phase 2: the pin and the area in the portal

Build: `get_map_config`, `set_property_location`, the `Property` fields, `useMapLocation` (loads Maps, places the pin, draws the lawn) and a **Lawn and pin** card on `PropertyView`.
Check automatically: the owner saves a location and the band follows; someone else's property looks missing; bad coordinates or an area over the limit are refused and nothing is saved; `get_map_config` fails when the key is missing; the types match `keys.json`. Playwright: the card shows the saved area and band; saving through the form changes it.
Check by hand on `evergro.local`: open a property, drop the pin, draw four corners, see the area.

### Phase 3: the map loads, staff check the lawn, and a clearer card (owner, 2026-12-01)

- **The map could not load.** Root cause in code, not the Google key: the lawn was made with `new Polygon({ paths: [] })`, which has no path, so `lawn.getPath().addListener` threw, the card showed "The map could not load" and a tap never added a corner (stuck at 0 of 3). Passing an `MVCArray` instead breaks Google's polygon code (`a.forEach is not a function`). Fix: make the polygon with `paths: [corners]` and read the path back with `getPath()`. A rejected key is now caught through Google's `gm_authFailure`: the console names the Google Cloud settings to check and the customer sees "The map is not available right now. Please contact us."
- **Outline for staff.** `Address.custom_lawn_outline` (JSON, hidden: the corners as `[{lat, lng}]`), saved by `set_property_location(..., outline)` with the area, and returned as `Property.lawnOutline` so **Change** starts from the saved lawn. 3 to 200 corners, each on the map, or the save is refused. `Address.custom_lawn_verified` (Check, **Verified by staff**) is cleared whenever the customer saves a new pin or outline. `Address.custom_lawn_map` (HTML) holds a map that `public/js/address.js` draws on the Address form in Desk: the pin and the outline on the satellite view. Staff may drag the pin, drag or add corners (a click adds one), which updates latitude, longitude, outline and area on the form; saving the Address sets the band as before. The key comes from `get_desk_map_key`, for Sales User and System Manager only.
- **Card redesign.** Edit mode has three steps (Place the pin, Tap the corners, Save) with the current one marked, a hint for the step, a large map (26 rem on a phone, 32 rem on a laptop, where the card spans the page while drawing), the live area on the map, **Undo last corner** and **Clear all** with icons, and **Save lawn**. Polygon colours come from the brand variables. View mode shows Lawn and Size band as two tiles.
- **Checks:** backend tests for the outline (stored, returned, clears Verified by staff), a bad outline and the staff-only key; Playwright: tapping the map adds corners, undo and clear work, three corners save, and no page error (fails on the old code), and the Address form in Desk shows the map and the check box. By hand: the screenshots on a phone and a laptop.

### Phase 4: measuring grass and paving, full screen, locked once verified (owner review 2, 2026-12-01)

The owner's direction, in the style of QuoteIQ's MapPro.

- **Full screen.** Measuring is its own screen, `/portal/account/properties/<id>/measure` (a real URL, so a refresh keeps it), with no portal chrome: a slim top bar (close, title, address search) and the tools at the bottom: a bottom sheet with 48 px targets on a phone, a floating bar with the keys (Enter, Backspace, Esc) on a laptop. The property screen keeps a **Lawn and paving** card with the Grass, Paving and Size band tiles and **Measure**, **Change** or **View**.
- **Search.** Google Places API (New) `AutocompleteSuggestion`, limited to South Africa (`includedRegionCodes: ["za"]`). The legacy `places.Autocomplete` widget is closed to keys made after March 2025 and is not enabled on ours. Enter without a pick, and the start position of a property with no pin, use Places Text Search, then the Geocoding API. On dev the key has Places API (New) but **not** the Geocoding API (`REQUEST_DENIED`), so the geocoder is only a fallback.
- **Drawing.** One engine, `frontend/src/services/measure/` (no Vue, no aliases), used by the portal and by the Address form through the Desk bundle `portal/public/js/lawn_measure.bundle.ts`. A tap adds a point; tapping the first point (shown large and yellow once three points exist), **Finish** or Enter closes the shape; **Undo** or Backspace takes the last point off; Esc drops the shape being drawn. A closed shape can be selected to drag its corners, change its type or delete it. Each shape shows its area in a label on the map.
- **Two types.** Grass (green) and paving (brown) from one map palette (`services/measure/palette.ts`), used by the portal and Desk. Several shapes of each; a total for each type.
- **Data.** `Address.custom_lawn_shapes` (JSON) holds all shapes; `custom_lawn_area` (grass, drives the band as before) and the new `custom_paving_area` are worked out from them on every Address save by `lawn_shapes.set_areas_from_shapes` (Address `validate`, before the band), with the same formula as Google's `computeArea`, so the browser never sets an area. Patch `move_lawn_outline_to_shapes` turns each `custom_lawn_outline` into one grass shape and removes the old field; safe to run twice.
- **Verified locks it.** `set_property_location(property_id, latitude, longitude, shapes)` refuses a save when **Verified by staff** is ticked (`PermissionError`, "Verified by Evergro. Contact us to change it."), and the portal shows the shapes read only with that line. A customer save no longer clears the tick. Staff edit in Desk and a Desk save keeps it.
- **Desk.** The `custom_lawn_map` field draws the same engine full width, with the address search, Grass and Paving totals, Undo, Finish, Delete shape and **Open full screen**. A change sets the shapes and both areas on the form; opening the form changes nothing.
- **Checks:** backend tests for the server areas (and the exact 123.92 m² of a 0.0001° square at the equator, which Vitest checks too), several shapes, bad shapes, the limit, the verified refusal (fails without the check), a Desk save keeping it verified and recomputing, the patch twice; Vitest for shapes and search; Playwright: draw grass (closed on its first point) and paving (closed with Finish), both totals, save, staff tick Verified in Desk, the portal shows it locked and the API answers 403; undo, Backspace and Esc; the Desk map with full screen.

### Phase 5: crosshair and Add point, a locked pin, Evergro controls, Paving stays Paving (owner, 2026-12-01 afternoon)

The owner's reference is QuoteIQ's map (`.claude/quoteiq/QuoteIQ Map.jpeg`): moving the map under a fixed dot is easier on a phone than tapping a dot.

- **Crosshair and Add point.** A fixed crosshair sits in the middle of the map (it never takes a tap). A big **Add point** button (accent yellow, full width in the phone's bottom sheet, in the floating bar on a laptop) adds the crosshair's spot as the next corner (`MeasureEditor.addCentrePoint`). Add point within about 28 screen pixels of the first corner closes the shape. While drawing, a thin white line runs from the last corner to the crosshair. On a mouse (`pointer: fine`) a click on the map still adds a corner; on a touch screen a tap adds nothing, so moving the map never adds a point (`isTapToAdd`).
- **Pin.** The pin is never draggable. **Move pin** (top left of the map) brings the map to the pin; the pin then follows the crosshair until **Done**, which saves its spot. Save and Add point wait until Done. An address search places the pin only when the property has none. Desk has the same **Move pin** and **Add point** buttons and the crosshair.
- **Controls.** Google's controls are all off (`disableDefaultUI`: no Street View, map type, zoom, camera or full screen). The screen draws its own zoom in and out buttons and the pin button, white with the brand ink, 44 px targets.
- **Bug: Paving went back to Grass.** Root cause: closed shapes were clickable, a click on one selected it, and `select()` overwrote the drawing type with that shape's type. Paving often sits inside or against the grass, so the next tap after choosing Paving landed on the grass and the paving was drawn as grass. Fix: the type of the next shape (`drawType`) is separate from a selected shape's type; selecting no longer changes it, and **Grass** or **Paving** with a shape selected retypes only that shape. Shapes no longer take taps (only the selected one, for its corner handles): a shape is selected by tapping its area label, so a tap over a shape is a point like any other.
- **Checks:** Vitest `editor.test.ts` with a fake Google Maps (`fakeMaps.ts`, which routes a tap to the topmost clickable polygon like Google): Paving stays Paving after a tap on the grass (fails on the old code with `expected 'grass' to be 'paving'`), a selected shape shows and retypes its own type, Add point adds the centre and closes on the first corner, taps add nothing on touch, the pin follows the crosshair only between Move pin and Done, a search does not move a placed pin, no default controls. Playwright: the desktop paving flow over the grass; on a phone (Pixel 7) a tap adds nothing, Add point draws, Move pin holds Save until Done, and no Google control is on the map.

### Phase 6: price per m² for now (owner, 2026-12-01 afternoon)

- **Settings.** Evergro Portal Settings gets a section **Area pricing**: `pricing_method` (Select `Per m²`, `Bands`, default `Per m²`), `weekly_rate_per_square_metre`, `weekly_minimum_per_visit`, `fortnightly_rate_per_square_metre`, `fortnightly_minimum_per_visit` and `weed_control_rate_per_square_metre` (Currency, no default). `fill_portal_settings_defaults` runs once more (a second line in `patches.txt`), so a site whose settings were saved before gets `Per m²`.
- **Price.** `area_pricing.get_area_price(grass_area, paving_area)` returns `{method, plans: [{frequency, visitsPerMonth, perVisit, perMonth}], weedControl}`. Per m² as Decisions 12 to 14. Bands: the band's plan cost is per month, per visit is the cost over the plan's `custom_visits_per_month`. A frequency with no rate (or no band plan) is left out; no grass area or an empty `plans` means the office quotes by hand. `get_band` and `get_band_price` stay as they are.
- **Portal.** `Property.isBandPricing`; the **Lawn and paving** card shows **Size band** only when it is true.
- **Checks:** backend tests: the rate times the area; the minimum wins for a small lawn; a frequency with no rate is left out; no rates gives no plans; weed control from the paving and none without paving or rate; under Bands the plan cost and per visit; `isBandPricing` follows the setting; the patch fills `Per m²` and keeps a chosen `Bands`. Vitest: the card hides the band tile under Per m². By hand: the settings section in Desk.

## Tests

`portal/tests/test_area_pricing.py`, `test_property_location.py`, `frontend/e2e/property-location.spec.ts` (also the Desk map since phase 4), Vitest for the area helpers and `services/measure/*.test.ts` (the editor itself since phase 5, `editor.test.ts`).

## Out of scope

Self-serve signup and prices on screen (spec 013), a Desk map, the 1 March increase, routes (`evergro_field`).

## Open questions

None. Answered by the owner on 2026-12-01: bands are gap-free between the smallest and the largest.

## Progress

- [x] Spec written (2026-12-01).
- [x] Phase 1 (2026-12-01): 13 tests in `test_area_pricing.py`.
- [x] Phase 2 (2026-12-01): 10 tests in `test_property_location.py`, 4 Vitest tests, 3 Playwright tests (`property-location.spec.ts`). The map itself (Google, tapping corners) was not driven in a browser: the test checks the card, the corner count and that Save waits for three corners. Check by hand on a device with the key.
- Changed from the plan: no Desk map editor (staff type the three fields). `Property` carries four flat keys instead of a nested object. Settings patch `fill_portal_settings_defaults` fills every unsaved field, because a Single saved by code stops serving the defaults of its others.
- 2026-12-01: Owner answer applied (`fix/010-019-owner-answers`): gap check in `lawn_area_band.py` (`assert_no_gap`, on save and on delete), 5 new tests in `test_area_pricing.py`.
- 2026-12-01: Phase 3 built (`fix/owner-review-2026-12-01`). The map error was a code bug, not the Google key: the key loads Maps JavaScript on `evergro.local:8000`. Production's key must still allow the production domain and Maps JavaScript and Geocoding (unchanged from Phase 2).
- 2026-12-01: Phase 4 built (`fix/owner-review-2-2026-12-01`), see the phase. Changed from the owner's list: the start position and Enter use Places Text Search before the geocoder, because the key has no Geocoding API. **Owner:** in Google Cloud, enable **Geocoding API** on the key (and add it to the key's API restrictions) for the fallback; check the production key has **Maps JavaScript API** and **Places API (New)** and allows `https://erp.landscapers.evergro.co.za/*` (this lane could not read production).
- 2026-12-01: Phase 5 built (`fix/019-measuring-crosshair`), see the phase. 10 Vitest tests in `editor.test.ts` with a fake Google Maps (`fakeMaps.ts`); the Paving test fails on the old editor (`expected 'grass' to be 'paving'`) and passes now. Two Playwright tests added to `property-location.spec.ts` (the desktop paving flow, and a Pixel 7 phone for the crosshair and the pin). Changed from the owner's list: the pin unlocks with a **Move pin** button rather than a long-press, because a long-press on a map that also pans is easy to trigger by accident and has no visible state; the button shows **Done** while the pin is free (assumed, confirm).
- 2026-12-01: Phase 6 built (`feat/019-price-per-square-metre`). 9 new backend tests in `test_area_pricing.py` (27 in all), 2 Vitest tests in `LawnMap.test.ts` (the per m² one failed before the card change), the property Playwright tests updated (no band tile under Per m²). Screenshots: `area-pricing-settings-desk-light.webp`, `property-phone-light.webp`, `property-laptop-light.webp`, `portal-settings-desk-light.webp`. The rates on dev are empty, as on production: staff fill them. Decisions 13 and 14 are assumed and wait for the owner. Changed from the plan: no new patch file; `fill_portal_settings_defaults` (safe to run twice) is listed again in `patches.txt` with a comment so it runs once more.
