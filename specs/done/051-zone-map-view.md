# Map view of Route Zones in Desk, and Google Maps savings

Date: 2026-12-05
Status: **Done** (2026-12-06): squash merged into local `main`; the owner checks it after.

## Problem

Staff can see only one zone at a time, on its form, so they cannot see which areas we cover, which properties have no zone or where people are waiting. Every map open and address search is also a new paid Google request.

## Goal

Staff choose **Map** in the Route Zone list's view switcher and see every zone and property on one map, search it, and click a zone or dot for details and links. The same work costs fewer Google requests.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where (owner) | The **Map** entry of the list view switcher on Route Zone, at `/app/route-zone/view/map`. The map only, inside Desk, zoomed out to show all zones |
| 2 | Which dots (owner) | Every customer Address with a pin, with or without a running subscription. Green = has a Route Zone, red = none, yellow = Address of a waitlisted CRM Lead |
| 3 | Search (owner) | Our zones, customers and addresses first (filtered in the browser, free), then Google address search |
| 4 | Click | A card on the map. Zone: name, weekday, crew, active, number of properties and waiting, link to the zone. Property: customer, address, zone, running subscription, links. Waiting: lead, address, link |
| 5 | Who sees it | The staff roles of spec 034 (Sales User, Sales Manager, System Manager) with read on Route Zone. Others are refused |
| 6 | Capacity | Not shown (not asked for) |
| 7 | One map (owner) | A page creates one Google map and reuses it when a screen opens again, in the Desk views and the measuring screens |
| 8 | Load when visible (owner) | Google Maps loads only when the map's box is on screen |
| 9 | Remembered lookups (owner) | Found places and their coordinates are kept in the browser's `localStorage` for 30 days, no longer (Google's terms). Suggestion lists are not stored. Per browser, not shared: a shared server cache would let a guest write what others read (assumed) |
| 10 | Never stored (owner) | Map images and tiles |
| 11 | Spending cap (owner) | The owner sets daily quota caps in Google Cloud; the steps are in the docs |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Route Zone` | Ours | The outlines and the list view | None |
| `Address` | Standard | The property and its pin | None |
| `Customer`, `Subscription` | Standard | The card's details | None |
| `CRM Lead` | Standard (CRM) | Waitlisted people | None |

Frappe's own Map view is Leaflet with one point per record of the listed doctype; it cannot draw our zones with other doctypes' points, so Route Zone replaces its body and keeps its menu entry and route.

## Data

No new fields, settings or patches. One staff API, `get_zone_map`: zones (name, weekday, crew, active, boundary), properties and waiting people with a pin.

## Phases

### Phase 1: the map with zones and dots

- Build: the Map menu entry, `get_zone_map`, zones and coloured dots fitted to the view, a legend with counts.
- Check automatically: backend tests for the payload, the colours' data and refusal of a customer; Playwright opens the view from the switcher.
- Check by hand: `/app/route-zone` > Map on `evergro.local`.

### Phase 2: cards and search

- Build: Decisions 3 and 4.
- Check automatically: Vitest for the local search; Playwright clicks a result and sees its card.
- Check by hand: search a zone, a customer and a suburb; click a zone and a dot.

### Phase 3: savings and docs

- Build: Decisions 7 to 11, guide, screenshots.
- Check automatically: Vitest for the 30 day expiry, a cache hit that calls no Google service, and one map instance across two mounts.
- Check by hand: open a zone form twice and search the same place twice; the browser's network tab shows no second lookup.

## Tests

As in the phases. Existing map tests (`route-zone-map`, `route-zone-pins`, `maps-have-search`, the measure unit tests) keep passing.

## Out of scope

Capacity per zone; editing zones on the list map; clustering; a server side geocode cache; changes to how zones are assigned.

## Open questions

1. (assumed) Decision 9: remembered per browser.

## Progress

- 2026-12-05: Spec written from the owner's answers of 2026-12-05.
- 2026-12-05: Phase 1 built. `portal/services/zone_map.py` (`get_zone_map`), `ZoneOverview` in `frontend/src/services/measure/overview.ts`, `route_zone_list.js` replaces `setup_view` and `refresh` of `frappe.views.MapView` for Route Zone only. Zone counts: properties by their Route Zone field, waiting people by pin inside the area. Disabled addresses are left out; an Address of both a customer and a waitlisted lead shows as the customer's. The map is `hybrid` (satellite with place names) so suburbs are readable when zoomed out. Checked: backend tests on `test-portal.local`, `zone-map-view` e2e on `evergro.local`.
- 2026-12-05: Phase 2 built. `overviewDetails.ts` holds the card words and the local search (every typed word must match; zones, then customers, then waiting people; 8 results). The Desk search box (`deskSearch.ts`) takes optional local results, listed at once above Google's; Enter takes the first of ours before asking Google. Google suggestions still show under our matches. A subscription link and a zone link show only when there is one. Checked: Vitest, `zone-map-view` and `maps-have-search` e2e (the list map is added to the latter).
- 2026-12-05: Phase 3 built. Decision 7: one `google.maps.Map` and its DOM node per page (not one per screen kind), borrowed through `sharedMap.ts`; the screen that had it removes its own overlays and listeners. The store is on `window` because each Desk bundle has its own copy of the module. Decision 8 covers the three Desk maps and both measuring screens; the offer's street field has no map box and still loads Google at once. Decision 9: text searches, picked suggestions and picked address parts (`getAddress`, which holds the address text as well as the coordinates) are kept; "nothing found" is not. A remembered pick ends no Places session, so the suggestions typed before it are billed per request. Decision 11: `docs/guides/cap-google-maps-spending.md`; console steps taken from Google's docs, not checked in our console. No data model change. Existing map e2e tests now scroll to the map first. A search repeated before Google has answered the first one still asks twice. Checked: Vitest, backend tests on `test-portal.local`, Playwright on `evergro.local`. Not checked: WebKit (Playwright's WebKit lacks system libraries here) and a real iPhone. Full backend suite: 943 tests, 1 error, `test_download_returns_the_invoice_pdf` (wkhtmltopdf cannot resolve the test site's host), a path this spec does not touch.
