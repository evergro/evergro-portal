# Maps: view a verified drawing, and a place search on every map

Date: 2026-12-02
Status: **Draft.** Small. Build first: staff need it to verify drawings (spec 028) and to draw zones (spec 031 puts zones first).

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
