# Maps: view a verified drawing, and a place search on every map

Date: 2026-12-02
Status: **Done** (Phases 0 to 3, 2026-12-02).

## Problem

Once **Verified by staff** is ticked, the Address form in Desk shows only a sentence and no map (spec 025 round 4), so staff cannot see the lawn, paving and beds they approved. The Route Zone map has no search (spec 021 Progress: "staff scroll and drag"), so drawing a zone in a new suburb means panning across Gauteng.

## Goal

Staff always see the drawing on a verified Address, read only. Every map in the app, in Desk, in the portal and in the offer flow, has a place search that jumps the map to a place.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Verified means view, not hide (owner, 2026-12-02) | The Address form mounts the same map with `MeasureEditor` `isReadOnly`: the pin, every shape in its colour with its area label, the Grass, Paving and Beds totals and zoom. No Add point, Move pin, Undo, Finish or Delete. A line above it: "Verified by staff. To change the drawing, untick **Verified by staff** and save, then tick it again." The server lock (spec 025 Decision 26, `assert_measure_unlocked`) is unchanged |
| 2 | Search on a read-only map | It moves the view only. It never places or moves the pin, and it changes nothing on the form |
| 3 | Every map (owner) | Five maps today: Desk Address (search since spec 019 Phase 4), Desk Address verified (new, Decision 1), Desk Route Zone (missing), portal measuring screen (has `PlaceSearchBox`), offer measure step (has `PlaceSearchBox`). After this spec all five have it. Any new map (spec 034's zone overview) must have it too: the Playwright check in Phase 3 lists every map mount |
| 4 | One search engine, two skins | `services/measure/places.ts` (`PlaceSearch`, Places API (New) limited to South Africa, Text Search then Geocoding as fallbacks) stays the one engine. The Desk DOM search box moves out of `lawn_measure.bundle.ts` into `services/measure/deskSearch.ts`, used by both Desk bundles; the portal keeps the Vue `PlaceSearchBox` |
| 5 | When Google refuses search | The box shows "Search is not available right now" and the map keeps working; one console line names the Google Cloud API to enable (as the key error of spec 019 Phase 3) |
| 6 | Other zones on the zone map | The Route Zone map also draws every other active zone, faint, not clickable, with a label "{zone} · {weekday}", so a new zone is not drawn over an old one by accident. Overlaps stay allowed (spec 021 Decision 5 takes the first by name) |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Address` | Standard (spec 019 fields) | `custom_lawn_map` draws the map, read only when `custom_lawn_verified` | None |
| `Route Zone` | Ours (spec 021) | `boundary_map` gets the search and the other zones | None |

## Data

No new doctype or field. API: `portal.api.portal.get_route_zone_outlines()` (Desk, Sales User and System Manager): every active zone's name, weekday and boundary.

## Phases

### Phase 0: facts

- On `evergro.local`: the verified demo Address (`Gomolemo-Billing` was verified on 2026-12-02) shows no map; the Route Zone form has no search; the key answers Places API (New) on `evergro.local:8000`. Record it.

### Phase 1: the verified drawing in Desk

- Build: `address.js` mounts the map read only when verified (Decision 1 and 2); the shared Desk search (Decision 4).
- Check automatically: Vitest: a read-only editor ignores clicks, Add point, keys and pin moves, and a search pans without a pin change; Playwright (Desk): a verified Address shows the map with its totals and no drawing tools, a search moves the view, and the form stays unchanged (not dirty).
- Check by hand: open the verified demo Address, search a suburb, zoom, see the drawing; screenshot `address-verified-map-desk-light.webp`.

### Phase 2: search and other zones on the Route Zone map

- Build: the search on `route_zone_map.bundle.ts`, `get_route_zone_outlines`, the faint other zones (Decision 6).
- Check automatically: backend: the outlines method refuses a Customer and a Guest and returns only active zones; Playwright (Desk): the zone form has a search box, a search moves the map, and a second zone is drawn faint with its label.
- Check by hand: draw a new zone next to the demo zone after searching for the suburb; screenshot `route-zone-search-desk-light.webp`; update `docs/guides/set-up-route-zones.md`.

### Phase 3: every map has search

- Build: Decision 5 (the refused-search message) on all five maps; one Playwright spec that opens each of the five maps and finds the search box.
- Check automatically: `frontend/e2e/maps-have-search.spec.ts` passes; with Places blocked in the test, the message shows and the map still draws.
- Check by hand: WebKit at 414 px for the two portal maps.

## Tests

Vitest `services/measure/editor.test.ts` (read only), `deskSearch.test.ts`; backend `test_route_zones.py` (outlines); Playwright `address-verified-map.spec.ts`, `route-zone-map.spec.ts`, `maps-have-search.spec.ts`.

## Out of scope

- Editing a verified drawing without unticking (decided against: one rule, the tick).
- Customer pins on the zone map (spec 034).

## Open questions

None.

## Progress

- 2026-12-02: Spec written from the owner's notes of 2026-12-02 (items 2 and 3).
- 2026-12-02: **Phase 0 done** (Playwright as `e2e-staff@example.com` on `evergro.local:8000`). `Gomolemo-Billing` is verified (pin and a 676 character drawing) and its **Lawn map** field shows only the sentence, no `.pm-map`. The Route Zone form (`Demo Tuesday zone`) has no input in its map field. Two active zones exist on dev: `Demo Tuesday zone` and `E2E offer zone`, both Tuesday. The key answers Places API (New) from the browser: Text Search for "Heidelberg, Gauteng" returned a location and Autocomplete for "Rosebank" five suggestions, with no console error. `MeasureEditor` already has `isReadOnly` (no map click, no mousemove guide, `addPoint`, `select`, `setPinMovable` and `handleKey` refuse, `goTo` places no pin), so Phase 1 adds the read-only mount, not a new mode.
- 2026-12-02: **Phase 1 done.** `address.js` always mounts the map and passes `isReadOnly` from **Verified by staff**. `lawn_measure.bundle.ts` read only: the green note of Decision 1, the search, **Open full screen**, the totals as plain labels (no active outline), **−** and **+** zoom buttons, no crosshair and no drawing tools; it never writes to the form. The search box moved to `frontend/src/services/measure/deskSearch.ts` (`mountDeskSearch`), exported from `services/measure/index.ts` for both Desk bundles. `MeasureEditor`: `setType` refuses on a read-only map, area labels are not buttons there, and `showPlace` (move the view at the place's own size, no pin, no zoom to 20) was split out of `goTo` for the zone map in Phase 2. Tests: Vitest `editor.test.ts` (read-only ignores taps, Add point, select, type, keys and Move pin; a search pans without a pin; `showPlace`) and `deskSearch.test.ts` (suggestions, Enter, not found), 178 pass; typecheck passes; Playwright `address-verified-map.spec.ts` (a verified Address made by `e2e_seed.seed_verified_address`, linked to no customer, shows the drawing, the totals 120 m² and 30 m², no drawing tool, a search for Heidelberg moves the view off the park, the pin fields are unchanged and the form is not dirty) and `property-location.spec.ts` pass. Hand check at 1280 px and 414 px in Chromium (Desk, light): `docs/images/guides/address-verified-map-desk-light.webp`; at 414 px the tools wrap under the map and nothing is cut. Docs: `set-up-a-property.md` section 6, `price-packages-and-offer-questions.md`, `where-to-find-it.md`. Changed from the plan: the zoom of Decision 1 is two buttons as well as the scroll wheel (decisions of 2026-12-02 #43).
- 2026-12-02: **Phase 2 done.** `route_zone_map.bundle.ts` has the shared search (**Search for a suburb or place**) and draws the other active zones faint white, not clickable, labelled "{zone} · {weekday}" (`MeasureEditor` option `outlines`, colours in `palette.ts` `OUTLINE_INK`). `portal.api.portal.get_route_zone_outlines()` → `route_zones.get_outlines()`: active zones with a boundary, by name. The map key and the outlines share one role check, `property_location.assert_desk_map_user()`. Tests: backend `test_route_zones.py` `TestZoneOutlines` (only active zones with a boundary; a customer and a guest are refused) and `test_api_guard.py` pass; Vitest (outlines are faint, unclickable and not shapes; `showPlace` caps the zoom; the Desk search closes on blur and Enter stops waiting suggestions) passes; Playwright `route-zone-map.spec.ts` (two zones from `e2e_seed.seed_zone_map` in Bloemfontein, far from every demo pin: the neighbour's label is on screen, the zone's own is not an outline, a search moves the view away, the form is not dirty) passes. Hand check: a new zone drawn over Parkview after searching it, next to the faint **Demo Tuesday zone · Tuesday**, not saved: `docs/images/guides/route-zone-search-desk-light.webp`; at 414 px the suggestion list first scrolled sideways, so long names now wrap. `docs/guides/set-up-route-zones.md` and `docs/reference/api.md` updated. Changed from the plan: (1) a search on the zone map goes no closer than zoom 16, because Text Search often returns one building and the zone map then showed a few houses (decisions #44); (2) the Desk search closes its list on blur and Enter cancels pending suggestions, because the list stayed open over the map and caught the first corner click; (3) `Sales Manager` may use the Desk maps too, since it is the role that writes Route Zones (decisions #45).
- 2026-12-02: **Phase 3 done.** `PlaceSearch` has `isAvailable` (false once Google refused both Places and geocoding; "nothing found" (`ZERO_RESULTS`) is not a refusal) and the shared text `SEARCH_UNAVAILABLE`, "Search is not available right now". The Desk box (`deskSearch.ts`, translated with `__`) and the portal `PlaceSearchBox` show it instead of "not found"; the map keeps working. Each refused service writes one console line naming its API (Places API (New), Geocoding API). The portal's verified "Your measurement" screen now shows the search too (it moves the view only), so all five maps have it. `frontend/e2e/maps-have-search.spec.ts` opens the five maps (Desk Address, Desk Address verified, Route Zone, portal measuring, offer measure step), finds each search box, and with Places answering 403 and geocoding aborted checks the message, that the map still draws and the two console lines: 10 pass. Vitest (`places.test.ts`, `deskSearch.test.ts`) 182 pass; typecheck and ruff pass. Hand check at 414 px: WebKit cannot start on this server (spec 040 Phase 0), so Chromium at 414 × 896 with touch: the portal measuring screen with search refused (`~/frappe-bench/.claude/walkthrough/2026-12-02/030-portal-measure-refused-phone.png`) and the offer measure step with suggestions that wrap (`030-offer-measure-search-phone.png`); the owner should open both on the iPhone. `measure-verified-phone-light.webp` retaken (it now shows the search). Found and fixed on the way: `e2e_seed.seed_lawn` and `seed_measure_demo` failed on a verified demo Address (the lock refused the new drawing in the same save that unticked it), which left the demo Address verified after the screenshot run; they now untick first. Changed from the plan: one console line per refused service rather than one in all (decisions #46); the customer's verified map shows the search (#47).
