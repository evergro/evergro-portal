# Route zones and visits from subscriptions

Date: 2026-12-01
Status: **Phase 1 done (2026-12-01).** Creates `Route Zone`, `Address.custom_route_zone`, `Subscription.custom_create_service_visits` and a daily job that writes `Service Visit`s. **Follow-up work moved to [spec 034](034-zones-in-daily-use.md); the map search to [spec 030](030-maps-read-only-and-place-search.md) (2026-12-02).**

## Problem

Every Service Visit is typed by hand in Desk (spec 017 Decision 12), so the Schedule tab is only as full as the office's patience. The owner wants each zone of the region on a fixed weekday with its crew (roadmap "Scale to branches"), and a subscription to create its own visits on that day (owner, 2026-12-01 afternoon). Nothing records the zones or which zone a property is in.

## Goal

- Staff draw a zone on the map in Desk, give it a weekday, a crew and a capacity per day.
- An Address with a pin falls in its zone by itself; staff may also set the zone by hand.
- A subscription with **Create service visits** gets its visits on the zone's weekday, weekly or fortnightly, a few weeks ahead, without anyone typing them. The customer sees them on Schedule.
- The next zone-day with room is known, so self-serve sign-up (spec 010 Phase 6, spec 013) can offer it.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Record | New doctype `Route Zone` (the diagram's name, `quoteiq/evergro-target.md` section 5, row 13: "a zone record linked from Address"). `Territory` was rejected: it sits on the Customer, and one customer's properties can be in different zones and on different days. Territory and Branch stay for branches (roadmap) |
| 2 | Fields | `zone_name` (Data, unique, the name), `weekday` (Select Monday to Saturday, required), `crew` (Link `Employee Group`, optional), `capacity_per_day` (Int, visits a zone-day holds, 0 = no limit), `boundary` (JSON, the polygon), `boundary_map` (HTML, where Desk draws it), `is_active` (Check, default on) |
| 3 | Area: polygon, not suburbs | A polygon drawn on the satellite map. The pin is already on the Address (spec 019) and the crew app routes from pins, so a point-in-polygon test places a property exactly. A suburb list was simpler to type, but breaks when a suburb is split between two days, when the suburb field is empty or spelt another way, and our Google key has no Geocoding API to turn a pin into a suburb. The drawing reuses the measuring engine (`services/measure`), so it costs one small Desk bundle. Assumed, confirm |
| 4 | Crew | `Employee Group` (standard ERPNext, a list of employees). Each generated visit gets one `Service Visit Crew Member` row for each employee in the group, so the budget splits as spec 006 Decision 8. Empty crew: the visit has no crew rows. One crew today; many crews later means more zones, each with its own crew and day, and nothing here assumes one crew. Assumed, confirm |
| 5 | The Address's zone | `Address.custom_route_zone` (Link Route Zone). Set by hand wins. Empty and the Address has a pin: Address `validate` fills it with the active zone whose polygon holds the pin (the first by name when two overlap). No pin or no zone: stays empty |
| 6 | Turning it on | `Subscription.custom_create_service_visits` (Check, default off), so the office turns it on one subscription at a time and nothing is created for a customer by surprise |
| 7 | Frequency | From the plan's `custom_visits_per_month`: 4 is every week, 2 every second week, 1 every fourth week. Any other number is refused with a message naming the plan. With several plans the most visits a month wins (the crew comes once and does all) |
| 8 | Which dates | Every zone weekday from the later of today and the subscription's `start_date`, up to `service_visit_weeks_ahead` weeks ahead (Evergro Portal Settings, Int, default 4), never after the subscription's `end_date`. Fortnightly counts from the first zone weekday on or after `start_date`, so the same dates come out on every run |
| 9 | Safe to run twice | A week (Monday to Sunday) is skipped when the subscription already has a Service Visit in it, whatever its status and day: a Rescheduled or Skipped visit is not made again, and a visit staff typed by hand on another day of that week is not doubled (found on dev, where the demo customer's hand-made visits are on Thursdays). Visits the job made are ordinary Service Visits: staff move, skip or delete them as before |
| 10 | Which subscriptions | Status `Active`, `Past Due Date`, `Unpaid` or `Trialling`, with the check on and a `custom_service_address` whose zone is set. One without an address or a zone is skipped and named in the Error Log once a run (no personal data) |
| 11 | One failure | Each subscription runs in a savepoint. A failure (for example no target rate for the budget, spec 006 Decision 7) rolls back that subscription only, goes to the Error Log with the subscription name, and the others go on |
| 12 | When | Daily (`scheduler_events`), and **Create visits now** on the Subscription form for staff (System Manager, Accounts Manager) |
| 13 | Capacity | Not applied to existing subscriptions: a customer already on the round keeps their day. `route_zones.get_next_open_day(zone, after)` returns the first zone-day with fewer Service Visits in the zone than `capacity_per_day`; self-serve sign-up offers it. Assumed, confirm |
| 14 | Visit details | `customer` and `address` from the subscription, `subscription`, `scheduled_date`, status `Upcoming`. `service` is filled by the budget from the plan (spec 006). No time window: the zone has none yet |

## Data

- `Route Zone` (new): fields as Decision 2. Autoname by `zone_name`. Permissions: System Manager and Sales Manager full; Sales User read.
- `Address.custom_route_zone` (Link Route Zone), in the **Lawn and property** section.
- `Subscription.custom_create_service_visits` (Check, default 0), under **Service Address**.
- `Evergro Portal Settings.service_visit_weeks_ahead` (Int, 4).

## Phases

### Phase 1: zones, the Address's zone, visits from a subscription (tracer bullet)

- Build: the doctype with its Desk map (`route_zone.js` + `route_zone_map.bundle.ts`, the measuring engine with one shape), `portal.services.route_zones` (`get_zone_for_point`, `set_address_zone`, `get_next_open_day`), `portal.services.visit_schedule` (`create_visits`, `create_visits_for_subscription`), the fields, the setting, the daily hook and the form button.
- Check automatically: point inside, outside and on a concave polygon; an inactive zone is ignored; a zone set by hand stays; weekly makes one visit each zone weekday for N weeks; fortnightly every second one with the same dates on a later run; a second run adds nothing; an existing Rescheduled visit on a date is not made again; a week with a hand-made visit on another day gets none; nothing after `end_date`; a subscription without the check, address or zone gets nothing; a failing subscription does not stop the next; the crew rows come from the Employee Group; the next open day skips a full day.
- Check by hand on `evergro.local`: draw a zone in Desk, save an Address with a pin inside, tick the check on its subscription, **Create visits now**, see the visits on the customer's Schedule.

## Tests

- Backend: `portal/tests/test_route_zones.py`, `portal/tests/test_visit_schedule.py`.
- Playwright: the customer's Schedule already shows Service Visits (`schedule.spec.ts`); no new flow.

## Out of scope

- Routes and stop order (`evergro_field`), time windows per zone, moving existing customers between zones in bulk, rain days and the July close.
- Visits for once-off Sales Orders.

## Open questions

None blocking. Decisions 3, 4 and 13 are assumed and wait for the owner.

## Progress

- 2026-12-01: Spec written.
- 2026-12-01: Phase 1 built (`feat/021-route-zones-and-visits`). 10 tests in `test_route_zones.py`, 11 in `test_visit_schedule.py`. Found on dev and fixed with a failing test first: the first rule (skip a date that has a visit) would have added a Tuesday next to the demo customer's hand-made Thursday visits, so a week with any visit now gets none (Decision 9). Also found: the visit budget refuses a visit with no target rate per man-hour, so staff set one before ticking the check (in the guide). Screenshots `route-zone-desk-light.webp`, `subscription-create-visits-desk-light.webp`, `address-property-desk-light.webp`; guide `set-up-route-zones.md`. Changed from the plan: the zone map has no address search (the Desk map key is enough; staff scroll and drag), and the demo seed `seed_route_zone` draws a zone round the public park used by the measuring screenshots.
- 2026-12-01: Fix (`fix/021-demo-seed`): the screenshot seed made ten upcoming Tuesday visits for the demo customer, which pushed the Skipped visit off the first page and failed `schedule.spec.ts` (3 tests). The seed now only ticks the check, and `clear_route_zone` undoes it after the screenshots. The visits it had made on `evergro.local` were deleted.
- 2026-12-06: Fix: after a zone change deleted and remade visits, the new visits' notifications (skipped, move requested, move declined) vanished. Frappe gave the new visits the deleted visits' numbers (a delete of the last number steps the series back), and the worker's later `delete_dynamic_links` of the deleted visits removed the new rows. On `evergro.local` the visits `SV-2026-01050` to `01052` were deleted and remade at 00:47:26, the rows written by 00:47:28 and the clean-up ran at 00:47:38. Service Visit is now named in its controller, which Frappe does not step back. Tests do not show it by themselves, because they run the clean-up at once. A site needs `migrate`.
