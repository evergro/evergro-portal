# Zones in daily use

Date: 2026-12-02
Status: **Done** (Phases 0 to 3, 2026-12-02). Follows spec 021 (Phase 1 done). Serves build order item 17f (re-zone existing customers).

## Problem

Zones exist (spec 021) but the office cannot see which properties are in which zone, which customers have no pin yet (none on production: the pin fields are not deployed), or how full a zone-day is. When staff move a property to another zone, the visits already made stay on the old weekday and the customer is not told.

## Goal

Staff see every zone with its properties on the map and in a report, find the properties still missing a pin, and move a property to another zone knowing its visits follow and the customer gets a notice with the new day.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Properties by zone | A Script Report **Properties by zone**: one row per Address that has a live subscription (`custom_service_address`): customer, zone, weekday, pin (yes or no), drawing verified, visits a month, the next visit. Filters: zone, "no pin", "no zone". The footer shows each zone's count against `capacity_per_day` |
| 2 | Pins on the zone map | The Route Zone form's map (spec 030) also shows the pins of the Addresses in this zone (green), and of waitlisted leads inside it (amber, spec 027), not clickable, with counts under the map: "14 properties · 3 waiting". No new page |
| 3 | No pins yet on production | The report's "no pin" filter is the re-zoning work list: staff open each Address, place the pin with the map (spec 019) and save; the zone fills itself (spec 021 Decision 5) |
| 4 | Moving a property (owner: with notice) | When an Address's `custom_route_zone` changes to a zone with another weekday, the job's future visits for its subscriptions move: Upcoming visits dated after the notice date are deleted and the daily job makes them on the new weekday. Visits up to the notice date stay as they are. The notice date is today plus `zone_change_notice_days` (Evergro Portal Settings, Int, default 7) |
| 5 | Which visits move | Only Upcoming visits with no arrival time, no photos and no crew hours (untouched). Completed, Skipped, Rescheduled and touched visits never move |
| 6 | The notice | An email from an Email Template **Visit day change** (fixture): "From {date} our team will visit {property} on {new weekday}s instead of {old weekday}s." It obeys **Visit reminders** in the customer's notification settings (spec 011 and 018). WhatsApp follows when the Business API template exists (build order 17e) |
| 7 | Capacity for new customers | Unchanged (spec 021 Decision 13): sign-up (spec 029) offers `get_next_open_day`. The report shows staff where a day is full |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Route Zone` | Ours | The map with its properties | None |
| `Address` | Standard (spec 019, 021 fields) | Its zone and pin | None |
| `Subscription` | Standard | Which visits belong to the property | None |
| `Service Visit` | Ours | Moved when the zone changes | None |
| `Email Template` | Standard | **Visit day change** | New fixture record |
| `Report` | Standard | **Properties by zone** | New report record |
| `Evergro Portal Settings` | Ours | `zone_change_notice_days` | New Int, default 7: how far ahead a day change starts. No standard setting holds it |

## Data

- `Evergro Portal Settings.zone_change_notice_days` (Int, 7).
- Report `portal/evergro/report/properties_by_zone/`; Email Template fixture **Visit day change**.
- API (Desk): `get_route_zone_pins(zone)` (Sales User, System Manager).

## Phases

### Phase 0: facts

- Production (read only): how many customer Addresses, how many live subscriptions with `custom_service_address` (27 of 27 on 2026-12-02), and that no Address has a pin field yet (spec 019 not deployed). Dev: the demo zone's properties.

### Phase 1: the report

- Build: **Properties by zone**.
- Check automatically: an Address with a live subscription and no pin shows with "no pin"; one in a zone shows its weekday and next visit; a cancelled subscription is left out; counts per zone.
- Check by hand: the report on `evergro.local`; screenshot `properties-by-zone-desk-light.webp`; guide `docs/guides/re-zone-customers.md`.

### Phase 2: pins on the zone map

- Build: `get_route_zone_pins`, the pins and counts on the Route Zone map.
- Check automatically: backend: the pins of one zone only, never for a Customer user; Playwright (Desk): the demo zone shows its pin and the count.

### Phase 3: moving a property moves its visits, with notice

- Build: the setting, the Address `on_update` that moves untouched visits after the notice date, the Email Template and its send.
- Check automatically: changing Tuesday to Thursday deletes only untouched Upcoming visits after the notice date and the job makes Thursdays after it; a visit with photos stays; the email goes once and not when the customer switched visit reminders off; a change to a zone with the same weekday moves nothing and sends nothing.
- Check by hand: move the demo property to a second zone and read the visits and the email in the Email Queue (not sent on dev).

## Tests

`portal/tests/test_properties_by_zone.py`, `test_zone_change.py`; Playwright `route-zone-map.spec.ts` (pins).

## Out of scope

- Routes and stop order (`evergro_field`), rain days, the July close.
- Choosing zones automatically from pins.

## Open questions

None blocking. Assumed: Decisions 4 (7 days' notice) and 5 (only untouched visits move).

## Progress

- 2026-12-02: Spec written. Carries spec 021's follow-up and order item 17f's portal part.
- 2026-12-02: Phase 0 facts. Production was not reachable for this agent (SSH not permitted); the facts of `decisions-2026-12-02.md` stand: 27 of 27 subscriptions have a service address, Address has no pin fields there (spec 019 not deployed), 0 Service Visits. Dev: Demo Tuesday zone serves one property (the demo customer's), E2E offer zone one sign-up.
- 2026-12-02: Phases 1 and 2 built. `services/zone_properties.py` (rows, zone counts, pins), the Script Report **Properties by zone** (filters zone, no pin, no zone; the zone counts as the report summary, red when a zone has more properties than its capacity a day), `portal.api.portal.get_route_zone_pins(zone)` (Sales User, Sales Manager, System Manager; points only, no names), `MeasureEditor` `dots`, and the pins and counts on the Route Zone map. Changed from the plan: served properties are dark green dots, not green, because the zone itself is drawn in lawn green (decisions #104); the counts sit at the left of the map's tool row. Tests: `test_properties_by_zone.py` (6), Vitest `editor.test.ts` (dots), Playwright `route-zone-pins.spec.ts` (a staff session, because the walk-through staff user has no password; `route-zone-map.spec.ts` still needs `E2E_STAFF_*`). Screenshot `properties-by-zone-desk-light.webp` (filtered on the demo zone so no real customer shows); guide `docs/guides/re-zone-customers.md`. Known: the demo zone's area label sits over its one dot at the default zoom; zoom in to see it. The maps-have-search list needs no change: no new map, the Route Zone map already has search.
- 2026-12-02: Phase 3 built. `Evergro Portal Settings.zone_change_notice_days` (Int, 7; the defaults patch runs again to fill it), the Email Template fixture **Visit day change**, `services/zone_change.py` on Address `on_update`: untouched Upcoming visits after the notice date are deleted and made again at once (`offer_subscription.make_first_visits`, which logs a setup gap instead of failing the save), then one email per customer. Changed from the plan: the email's date is the first visit actually made on the new day, a week later than the first new weekday when that week kept its old visit (decisions #106); only subscriptions that make their own visits move (#107); the email goes to `Customer.email_id`, else the first portal login (#108). Tests: `test_zone_change.py` (5). Hand check on `evergro.local`: the demo second property moved from Demo Tuesday zone to E2E map zone B: 8 December kept, 15, 22 and 29 December deleted, 17 and 24 December made, one **Visit day change** email in the Email Queue; then put back with `clear_member_offer_plan`. Known edge: a fortnightly plan can get a first new-day visit inside the notice window when that window holds one of its empty weeks. WhatsApp follows with build order 17e.
