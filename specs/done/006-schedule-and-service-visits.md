# Schedule and service visits

Date: 2026-11-23
Status: **Done** (2026-11-28), waiting for the owner's check. Phases 7 to 11 were added the same day after the owner's reviews. Revised 2026-11-28 with the owner. Creates the `Service Visit` doctype. Home (005) and the crew app depend on it.

## Problem

Schedule has a calendar and a list, and a detail screen for each visit, but the calendar is hard-coded to one June and nothing stores visits. A visit also has no link to what the customer pays for, so the office cannot tell whether a visit earned its time.

## Goal

A customer sees their visits in a month calendar and in a filtered list, and opens any visit to see what was done, the times, notes, the team, and before and after photos. For a skipped or rescheduled visit they see the reason. On a desktop the details load beside the list, never on another page. Staff and the crew app can compare the hours a visit was budgeted with the hours it took.

## What the mockup does

- `ScheduleView`: Calendar and List toggle, a hard-coded 30-day month, dot colours by status, the visit opens inline and then on a separate page (`VisitDetailView`).
- Status values: `Completed`, `Skipped`, `Rescheduled`, `Upcoming`. Arrival and finish times and before and after photos on the detail.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Doctype | New `Service Visit` (confirmed 2026-11-27) with children `Service Visit Task` and `Service Visit Crew Member`. `Maintenance Visit` was rejected: no skipped or rescheduled status, no photos, no arrival and finish times, no link to the plan price, no budgeted hours and no crew split |
| 2 | Status | The mockup's four: `Upcoming`, `Completed`, `Skipped`, `Rescheduled`. Colours: green completed, red skipped, yellow (accent) rescheduled, grey upcoming. A visit the customer cancels is `Skipped` with the reason. Confirmed 2026-11-28 |
| 3 | Rescheduled | The original visit has status `Rescheduled` and `rescheduled_to` points to the new visit. The new visit is `Upcoming`. The detail shows the reason and a link to the new visit |
| 4 | What the customer sees | Everything the mockup shows: time window, arrival and finish times and time on site, tasks, summary, notes, team and team note, before and after photos, and the reason with the new date |
| 5 | Photos | Private files. Permission hooks let a customer read a `Service Visit` that is theirs, so Frappe serves its private photos to them |
| 6 | Budgeted hours | `budgeted_hours = visit_revenue / target_rate`. `visit_revenue` is the price of one visit: for each plan row on the subscription whose plan's `item` is the visit's `service`, ERPNext's own `get_plan_rate(plan, qty, customer)` times `qty`, summed, then divided by the plan's `custom_visits_per_month`. This is the same rate the subscription invoices with, so `Fixed Rate` and `Based On Price List` plans both work. A billing interval other than one month stops with a clear error. Example: R800 a month, 4 weekly visits, R200 a visit. At a target of R200 an hour that is 1 hour. Confirmed 2026-11-28 |
| 7 | Target rate | `custom_target_hourly_rate` on `Item` (the service). If blank, `custom_default_target_hourly_rate` on the default `Company` (as spec 012 reads support numbers). If both are blank, saving stops with an error that names both fields. No settings doctype. The rate used is copied onto the visit as `target_rate`, so later changes to the Item do not rewrite history |
| 8 | Crew split | The `crew` table has one row for each `Employee` on the visit. `allocated_hours = budgeted_hours / number of rows`. Two people on a 1 hour budget get 30 minutes each. The field app fills `actual_hours` for each row. A row with none counts the time on site (`finish_time` minus `arrival_time`). Pointing a row at a team of employees is a later change. The customer sees the crew's first names as the team |
| 9 | Efficiency | Stored on the visit when it saves: `actual_man_hours` (sum of `actual_hours`), `hours_variance` (budgeted minus actual) and `revenue_per_man_hour` (revenue divided by actual hours, blank while actual is 0). Customers never see budget, rate or efficiency fields. Staff read them in Desk list and report view. A dedicated report is a later spec |
| 10 | Who writes visits | Staff in Desk for now, and the crew app later (`evergro_field`). Both apps use the doctype, so it follows the global shared-doctype rule: the portal creates it only if it does not exist, and if it exists without a field the portal needs, install stops with an error that names the field |
| 11 | Desktop layout | Two columns from the `lg` breakpoint (1024 px). Left: the List and Calendar toggle, then either the filtered list or the calendar, never both (changed 2026-11-28, Phase 7). Each column scrolls on its own, so the end of a long visit never needs the list scrolled. Right: the visit details. Picking a visit from the calendar or the list loads it on the right and puts its id in the URL (`/portal/schedule/<id>`), so a refresh keeps it. There is no inline preview and no separate page. With no id in the URL the next upcoming visit (else the latest) is selected |
| 12 | Mobile layout | Below `lg` there is one column with a Calendar and List toggle, as in the mockup. In the list a visit expands to the mockup's inline preview, and **View more** opens it full screen. In the calendar, tapping a marked day opens that visit full screen straight away. Full screen uses the same URL (`/portal/schedule/<id>`) with the parent Back (spec 004). The same components serve both sizes |
| 13 | Calendar | A real month grid. Today is highlighted. A **Today** button jumps back to the current month and selects today. A month picker and a year picker (`frappe-ui` `Select`) plus previous and next arrows. The earliest month is the month the customer joined (`Customer.creation`) or their first visit, whichever is earlier. The latest month is the month of the last visit, or next month if that is later. The chosen month is in the URL (`?month=2026-11`) |
| 14 | Dot legend | Shown under the calendar only, never above the list. Colours as Decision 2 |
| 15 | Hover and selection | One state for each cell: rest, hover (soft background, only on a day with a visit), today (outline ring), selected (solid primary, white text, and the dot gets a white ring). Selected does not change on hover. A day with no visit has no hover and a default cursor. Today and selected can both apply |
| 16 | List filters | Shown with the list only, never with the calendar. Status (`All` and the four statuses), Service, and Year. Built with three `frappe-ui` `Select`s in one row (five status buttons do not fit a 390 px phone). The list shows upcoming visits first, the next one on top, then past visits newest first. Past visits load by themselves as you scroll down (changed 2026-11-28, Phase 8). Filters are in the URL (`?status=Completed&service=...&year=2026`) |
| 17 | Range and paging | `get_visits(month, status, service, year, start, page_length)`. The calendar passes `month`. The list passes the filters and `start` |
| 18 | Hidden from customers | Revenue, target rate, budgeted, allocated and actual hours, variance and revenue per man-hour |
| 19 | Rate us | A completed visit ends with a **Rate us on Google** card that opens the review page in a new tab. The link is `custom_google_review_url` on the default `Company`, so staff can change it without a release. No link set means no card (Phase 9) |
| 20 | Subscription cancel | ERPNext v15.121.3 `Subscription.cancel_subscription` compares `nowdate()` (text) with `current_invoice_start` (a date) and fails in Desk for every active subscription billed at the end of the period. The portal overrides `Subscription` (`override_doctype_class`) and fixes only that comparison. Remove the override when ERPNext fixes it; move it to `evergro_core` when that app exists. Chosen by the owner 2026-11-28 (Phase 10) |

## Data

Full fields are in `data-model.md`. This spec adds `Service Visit`, `Service Visit Task`, `Service Visit Crew Member`, and three custom fields: `Item.custom_target_hourly_rate`, `Company.custom_default_target_hourly_rate` and `Subscription Plan.custom_visits_per_month` (moved here from spec 008, because the budget needs it).

The `Visit` type in `src/types/index.ts` keeps the mockup's fields and adds `isoDate` (the calendar needs a real date) and `newVisitId` (the link to the new visit):

```ts
export type VisitStatus = "Completed" | "Upcoming" | "Skipped" | "Rescheduled";

export interface Visit {
  id: string;
  isoDate: string; // 2026-11-28
  date: string; // Saturday, 28 November 2026
  month: string; // November 2026
  day: number;
  timeWindow: string;
  property: string;
  service: string;
  status: VisitStatus;
  arrival?: string;
  finish?: string;
  summary?: string;
  notes?: string;
  reason?: string;
  newDate?: string;
  newVisitId?: string;
  beforePhoto?: string;
  afterPhoto?: string;
  tasks?: string[];
  team?: string; // crew first names, "Sipho and Thabo"
  teamNote?: string;
}

export interface ScheduleOptions {
  firstMonth: string; // YYYY-MM
  lastMonth: string; // YYYY-MM
  services: string[];
}
```

## Code

```python
# portal/api/portal.py
@frappe.whitelist()
def get_schedule_options() -> dict:
	return visits.get_options(get_customer_for_session())


@frappe.whitelist()
def get_visits(month=None, status=None, service=None, year=None, start=0, page_length=20) -> list[dict]:
	return visits.list_visits(get_customer_for_session(), month, status, service, year, start, page_length)


@frappe.whitelist()
def get_visit(visit_id: str) -> dict:
	customer = get_customer_for_session()
	assert_owns("Service Visit", visit_id, customer)
	return visits.get_visit(visit_id)
```

```python
# portal/permissions.py
def has_service_visit_permission(doc, user=None, permission_type=None):
	if "System Manager" in frappe.get_roles(user):
		return True
	if permission_type != "read":
		return False
	return doc.customer in get_parents_for_user("Customer", user or frappe.session.user)
```

```python
# portal/hooks.py
has_permission = {"Service Visit": "portal.permissions.has_service_visit_permission"}
```

Budget maths lives in one small service class `VisitBudget`, called from the `ServiceVisit` controller's `validate`, so the crew app gets the same result. Frontend data goes through composables in `src/data/`: `useScheduleOptions`, `useVisits(filters)` and `useVisit(id)`, all `createResource`.

## Phases

### Phase 0: facts

- Check `Service Visit` does not already exist (for example from `evergro_field`). Check how the crew records visits today (Connecteam, notes, nothing). Write it here.
- Read a real `Subscription` and its `Subscription Plan` rows: is `cost` per billing period, and can a subscription hold several plans? Decide how `visit_revenue` is picked when it does. Billing interval other than one month is refused with a clear error.
- Confirm `Employee` is available on `evergro.local` for the crew link, and how the default `Company` is found.
- Check the private-file behaviour: attach a private image to any doctype the customer cannot read, and confirm the customer gets 403 on `/private/files/...`.
- Confirm `frappe-ui` 1.2.0 has what we use (`Select`, `TabButtons`, `FormControl`, `Avatar`). It has no calendar component, so the month grid stays custom.
- Reproduce the calendar hover problem at 390 px and 1280 px with `agent-browser` and write down which classes cause it.
- List the status words in `Visit` in `types/index.ts` and in `ScheduleView`, and make sure the doctype's `status` options match them exactly.

### Phase 1: the doctype and the budget

- Create the three doctypes and the three custom fields (fixtures). Validation: `Skipped` needs a reason; `Rescheduled` needs a reason and a `rescheduled_to` visit; `finish_time` after `arrival_time`; `window_end` after `window_start`; crew rows must be distinct employees; budget fields computed as Decisions 6 to 9 say. A visit with no `subscription` saves with the budget fields blank.
- Backend tests: R800 a month with 4 visits and a R200 target gives 1 hour; two crew give 0.5 each; three give a third each; the Item rate beats the Company rate; both blank gives the named error; a crew row with no actual hours counts the time on site; each status rule; changing the Item rate does not change a saved visit; variance and revenue per man-hour. Mutation check: change the divisor and watch the test fail.
- Hand check: create a visit of each status in Desk, and one for a customer with a weekly plan, and watch the hours fill in as crew rows are added.

### Phase 2: list and the desktop detail panel

- `get_visits`, `get_visit` and `get_schedule_options`, all checking ownership. `useVisits`, `useVisit`, `useScheduleOptions`. `ScheduleView` becomes one view with the list on the left and the detail on the right from `lg`. Below `lg` the list keeps the mockup's inline preview with **View more** to the full-screen detail. `VisitDetailView` becomes a `VisitDetail` component that both use, rendering everything the mockup had (photos come in Phase 5). The hard-coded month goes.
- Backend tests: month filter, empty result, only own visits, another customer's id gives "not found", bad month text gives a clear error, paging. Vitest: the list groups by month. Playwright: open a visit at 1280 px and see the URL change without leaving the page, refresh and keep it; at 390 px expand a visit in the list, then View more to the full-screen detail with Back. Open a completed and a skipped visit and see the times and the reason.
- Hand check: both sizes.

### Phase 3: list filters

- Status, Service and Year filters with their URL parameters. Load more.
- Backend tests: each filter alone and together. Playwright: filter, refresh, filters stay.

### Phase 4: calendar

- Month grid, Today button, month and year pickers, arrows, the earliest and latest month from `get_schedule_options`, the hover rules in Decision 15, the legend under the grid only. Clicking a marked day loads its visit on the right on a desktop, and opens it full screen on a phone.
- Vitest: the grid for a 28-day, 31-day and leap-year February, weeks starting on Monday, the earliest and latest month limits, and the status to dot colour map. Playwright: go to the joining month, press Today, change year, refresh, keep the month.
- Hand check: hover each state at both sizes in light and dark, and compare with the Phase 0 screenshot.

### Phase 5: photos, permissions and the rescheduled link

- Add the `has_permission` hook. `get_visit` returns the photo URLs. Backend test: the customer's user can read their visit and cannot read another's. Playwright: a photo loads for the owner and gives 403 for another customer.
- On a rescheduled visit, show the reason and a link to the new visit.

### Phase 6: docs

- Light and dark screenshots for `docs/`, for both the desktop two-column view and the mobile view. Update `ARCHITECTURE.md` and run `python3 scripts/generate_tree.py --write`.

### Phase 7: one view at a time and independent scrolling

- The List and Calendar toggle shows at every width. On a desktop the left column shows the list (with its filters) or the calendar (with its legend), never both. From `lg` the two columns each scroll on their own inside the screen height.
- Playwright: on a laptop the calendar is hidden in List and the list and filters are hidden in Calendar; scrolling the right column to its end leaves the left column where it was.

### Phase 8: list loads past visits as you scroll

- Remove **Show more**. A sentinel at the end of the list loads the next page of past visits when it comes into view. Upcoming visits stay on top, next first.
- Vitest: the list asks for more when the end is reached and there are more. Playwright: scrolling to the end of the list loads older visits.

### Phase 9: rate us

- `Company.custom_google_review_url` (Data, URL) as a fixture. `get_schedule_options` returns it as `reviewUrl`. A completed visit shows the card. Set it on `evergro.local` to `https://g.page/r/CfVHT0_brpCKEBM/review`.
- Backend test: `reviewUrl` comes from the default Company, `null` when blank. Playwright: a completed visit shows the link with that address and opens in a new tab; an upcoming one does not.

### Phase 10: subscription cancel in Desk

- `portal/overrides/subscription.py` with `EvergroSubscription.cancel_subscription`, comparing dates as dates. Hook `override_doctype_class`.
- Backend test: cancelling an active subscription works and sets status `Cancelled`. Revert check: without the override the test fails with the `TypeError`. Hand check: **Cancel Subscription** in Desk.

### Phase 11: heading, sticky controls, quiet scrollbars

- On a desktop the "Your garden, on track" heading spans both columns. The List and Calendar switch and the list filters stay at the top of the left column while the list scrolls (sticky on a phone too). The two columns use a thin scrollbar that shows only on hover, so no line separates the columns. Account gets space between the profile and the options on a desktop (the only Account change, owned by spec 007).
- Playwright: the heading is above both columns; the switch and filters stay in view after the list scrolls. Hand check at 1280 and 390 px.

## Tests

- Backend: `portal/tests/test_service_visit.py` (doctype and budget), `test_visits_api.py`.
- Vitest: calendar grid and colour map, list grouping.
- Playwright: `e2e/schedule.spec.ts`.

## Out of scope

- Customers rescheduling or cancelling from the portal. That needs rules (one week notice) and its own spec. For now the office marks the visit `Skipped` or `Rescheduled`.
- Crew rows that point to a team of employees.
- Creating visits from the subscription automatically.
- The crew app, and a Desk efficiency report.

## Open questions

1. Should visits be generated from each Subscription automatically (one for each week)? Default: no, staff or the crew app create them for now.

## Progress

- [x] Phase 0 (2026-11-28)
  - No `Service Visit`, `Service Visit Task` or crew doctype exists on `evergro.local`. `evergro_field` is not installed. Only the standard `Maintenance Visit` exists. How the crew records visits today is not answered yet (asked the owner).
  - Data on the site is test data: 2 customers (`Gomolemo` from 2026-10-05, `Another Gomolemo` from 2026-11-28), 4 subscriptions all for `Gomolemo`, each with one plan row, plan `Weekly Maintenance` (item `Something`, `Fixed Rate`, R25, billing interval Month 1). The quantities are 2, 4, 5 and 50, so `qty` means "units of the plan", not visits. That is why `visit_revenue` multiplies by `qty` and divides by `custom_visits_per_month`. A subscription can hold several plan rows (child table `Subscription Plan Detail`). Changed from the plan: `visit_revenue` uses ERPNext's `get_plan_rate` instead of reading `cost`, so price list plans work too.
  - `Employee` exists (ERPNext), with 0 rows on the dev site, so Phase 1 tests create their own. The default company is `Evergro` (Global Defaults `company`).
  - frappe-ui 1.2.0 exports `Select`, `TabButtons`, `FormControl`, `Avatar`, `Badge`, `DatePicker`. `DateCalendar` (in `frappe-ui/experimental`) has month and year pickers, min and max, and a Today button, but no slot for a day cell, so it cannot show status dots. The month grid stays custom, built to look like it. The experimental event `Calendar` is a week and day planner and is not used.
  - Status words: `Completed`, `Upcoming`, `Skipped`, `Rescheduled` in `types/index.ts`, `ScheduleView`, `StatusBadge`, `VisitDetailView` and `HomeView`. The doctype uses exactly these.
  - Private files: a private image attached to `Company` returned 403 to a logged-in `Customer` website user and to a guest. The temporary user, contact and file were deleted.
  - Calendar hover, confirmed in Chrome at 390 px and 1280 px (redone 2026-11-28 after `libasound2t64` was installed): `hover:bg-primary-soft` comes after `hover:bg-primary` in the stylesheet, so hovering the **selected** day turns it pale while its number stays white, and the number disappears. Also: every day has a hover, even days with no visit; clicking an empty day clears the selection; day 1 is always under Monday (1 June 2025 was a Sunday); there is no today mark (the "Today · 12" label is hard-coded); on desktop the square cells grow to about 110 px. Decision 15 covers all of these.
  - A portal login is linked to a customer through the Customer's **Portal Users** table (`get_parents_for_user`), not through a Contact. Test data must use that table.
- [x] Phase 1 (2026-11-28)
  - `Service Visit`, `Service Visit Task` and `Service Visit Crew Member` in module `Evergro`. Custom fields `Item.custom_target_hourly_rate`, `Company.custom_default_target_hourly_rate` and `Subscription Plan.custom_visits_per_month` as fixtures. The budget is `portal/services/visit_budget.py` (`VisitBudget`), called from the controller's `validate`.
  - Revenue and target rate are copied when the visit is new, when its subscription or service changes, or when no rate was copied yet. A later Item or price change leaves saved visits alone.
  - When `service` is blank and the subscription's plans all sell one item, the visit takes that item. A subscription for another customer is refused. A plan that does not bill monthly, or has no visits per month, stops with an error that names it.
  - Times are compared as times (`to_timedelta`), not text, because "9:00" sorts after "10:00" as text. A test covers it.
  - Added (not in the plan): `portal/install.py` checks after install and migrate that every field the portal reads is on the shared doctypes, and stops with an error that names a missing one.
  - Added (not in the plan): `portal/tests/e2e_seed.py` makes demo data for Playwright and screenshots: `E2E Schedule Customer` with 20 weekly visits around today (completed with times, tasks, crew and private photos, one skipped, one rescheduled to the last upcoming visit) and `E2E Other Customer` with one. Passwords come from `E2E_CUSTOMER_PASSWORD` and `E2E_OTHER_PASSWORD` in `~/.config/evergro/e2e.env`. Frappe reuses a File with identical content, so each seeded photo carries its visit's name.
  - Tests: `test_service_visit.py`, 21 tests (each status rule, time order, crew once, R800 / 4 visits / R200 = 1 hour, quantity, 2 and 3 crew, Item rate beats Company rate, both blank names both fields, a later rate change, variance and revenue per man-hour, time on site for a crew row without hours, no subscription, plan without visits per month, someone else's subscription). Full suite 82 passed. Mutation checks: without the divide by visits per month 7 tests fail; without the Skipped rule `test_skipped_needs_a_reason` fails.
  - Hand check in Desk as staff: a seeded completed visit shows the outcome, tasks, private photos, crew Sipho and Thabo at 0.50 hours each, revenue R200, target R200, budget 1, actual 1.84, variance -0.84, revenue per man-hour R108.70.
- [x] Phase 2 (2026-11-28)
  - API: `get_schedule_options`, `get_visits` and `get_visit` in `portal.api.portal`, served by `portal/services/visits.py` and `serialize_visit`. The customer comes from the session. `get_visit` checks ownership and answers "not found" for someone else's visit.
  - Changed from the plan: `ScheduleOptions` has `services` as `{ id, name }` (the filter needs the Item code and its name) and a new `defaultVisitId` (the visit a desktop shows first, so no second request). `Visit` gains `isoDate` and `newVisitId`. Every key is always sent, with null for no value, so the shape test compares exact keys.
  - Changed from the plan: the list groups upcoming visits under **Coming up**, soonest first, then the rest by month, newest first. Grouping strictly by month would put a month twice (its upcoming and its past visits).
  - Frontend: `src/data/useVisits.ts` (`useScheduleOptions`, `useVisitList` with Show more, `useMonthVisits`, `useVisit`). `VisitDetailView` became `VisitDetail`, used beside the list from `lg` and full screen below it. `/portal/schedule/:id` renders `ScheduleView` with a `splitView` route flag, so the header shows Back and the title only below `lg`. Scroll stays put when a desktop swaps the visit. Status colours live in `visitStatus.ts`.
  - Bug found and fixed while testing: on a phone, tapping a card navigated instead of opening the preview, because `RouterLink` handles the click before a listener on it can cancel it. The card uses `RouterLink`'s `custom` slot and navigates itself only on a wide screen.
  - The API guard test now treats any `*_id` argument as a record id, so `get_visit(visit_id)` needs (and has) an ownership test.
  - Tests: `test_visits_api.py` 15 tests (month, empty month, own visits only, bad month text, order, paging, keys, completed and rescheduled shape, budget never returned, another customer's id, options range, services and default visit). Vitest `VisitList.test.ts` (grouping, selected, Show more). Playwright `e2e/schedule.spec.ts` (laptop: next visit beside the list, pick, URL, refresh; skipped reason; phone: preview, View more, Back; another customer's visit is not found).
  - The calendar is not shown in this phase; Phase 4 brings it back.
  - Hand check at 1280 px and 390 px with the demo customer: the list on the left and the visit on the right, the phone's full-screen visit with Back.
- [x] Phase 3 (2026-11-28). Committed together with Phase 2, because both changed the same files.
  - `VisitFilters.vue`: Status, Service and Year as three `frappe-ui` `Select`s, with "All" as an empty value. Filters are in the URL (`?status=&service=&year=`), and picking a visit keeps the query, so the list stays filtered beside it. An unknown status gives a clear error.
  - Changed from the plan: `Select` instead of `TabButtons` for status (Decision 16).
  - **Bug found and fixed:** Frappe v15 fills every empty Time field with the time of saving, both on the server (`Document._set_defaults`) and in a new Desk form. Every upcoming visit showed "Arrived" and "Finished" at the time it was created. `ServiceVisit._set_defaults` clears the time fields that were blank before Frappe's defaults, and `service_visit.js` clears them on a new Desk form. Test `test_blank_times_stay_blank` failed before the fix and passes after. Playwright checks that the next visit shows its time window and no arrival.
  - Tests: 5 more in `test_visits_api.py` (each filter, together, unknown status). Playwright: filter, refresh, pick a visit, the filter stays.
  - Full Playwright run: 33 passed, 3 failed (`access`, `customers`, `shell`), all 3 pass when run again on their own. Recorded as flaky under the load of the full run; checked again in Phase 6.
- [x] Phase 4 (2026-11-28)
  - `calendarGrid.ts` (month maths, weeks start on Monday, range limits) and `ScheduleCalendar.vue`. The calendar card follows the mockup: the month as a title with **Today** on the right, then previous and next arrows around a month and a year `Select` that only offer months between the first and last month. The legend is inside the calendar card only.
  - The month is in the URL (`?month=2026-11`) and clamped to the range. On a phone the List and Calendar toggle is in the URL too (`?view=calendar`). On a desktop both show, calendar above the list.
  - Hover and selection, measured in Chrome at 1280 and 390 px: selected stays dark green with white text on hover; a day with a visit gets the soft hover and a pointer; a day with no visit is plain text with no hover or click; today has an inset line in the brand colour.
  - Changed from the plan: today's line is an inset shadow from `--color-primary`, because Tailwind's ring colour comes from the frappe-ui preset and showed blue. The selected list card uses a brand border for the same reason.
  - Changed from the plan: on a phone nothing is marked as picked until a visit is open (`useWideScreen`), because the default visit only shows on a desktop.
  - Tests: Vitest `calendarGrid.test.ts` (28, 29 and 31 days, Monday start for four months, add and clamp months, year and month lists, month text, today, the four dot colours). Playwright: back to the first month where Previous stops, refresh keeps the month, Today returns, the year list, a marked day on a laptop loads beside the calendar, and on a phone the legend shows only with the calendar and a marked day opens the visit full screen with Back.
- Demo data for an existing test customer (asked by the owner on 2026-11-28): `seed_customer_visits(customer)` in `portal/tests/e2e_seed.py` gives a customer that has an address the same 20 demo visits, on a demo subscription for the R800 plan that is set to Cancelled at once so it never invoices. Running it again replaces only the visits on that subscription. ERPNext's `cancel_subscription` fails on a new subscription (it compares a text date with a date), so the seed sets the status directly. Run for `Gomolemo` on `evergro.local`.
- [x] Phase 5 (2026-11-28)
  - `portal/permissions.py` with `has_permission` and `permission_query_conditions` for `Service Visit`. A customer (website user) can read, select and print only their own visits, and a list returns only theirs. Staff (system users) get no opinion from the hook, so their roles decide as before. The `Customer` role has read on the doctype, and the hook narrows it.
  - Changed from the plan: the hook finds the customers from `Portal User` by the user it is asked about, not `get_parents_for_user`, which only knows the session user. `permission_query_conditions` was added (not in the plan) so `/api/resource` lists cannot show other customers' visits.
  - `get_visit` returns `beforePhoto` and `afterPhoto` as the private file URLs. Frappe serves a private file to whoever can read the record it is attached to, so the owner gets it and others get 403.
  - The rescheduled visit's reason card links to the new visit ("See the new visit"), and the phone preview's new date is a link.
  - Tests: `test_visit_permissions.py` 6 tests (own visit, another customer's visit, no write or delete, list, staff, the private photo follows the visit). With the `has_permission` hook removed, the two cross-customer tests fail. Playwright: the rescheduled visit links to the new one; the before photo loads for the owner (200) and gives 403 to the other demo customer. Backend suite: 110 passed.
  - Test environment note: `bench start`'s server sometimes restarts during a Playwright run (it shows as `ERR_EMPTY_RESPONSE` at login). The failing test passes when run again. It is the dev server reloading, not the app.
- [x] Phase 6 (2026-11-28)
  - Docs: new guides `docs/guides/see-your-visits.md` (customers) and `docs/guides/add-a-service-visit.md` (staff in Desk), `Service Visit` and the three custom fields in `docs/reference/doctypes.md`, the three methods in `docs/reference/api.md`, the demo data in `docs/development/run-locally.md`, and the guides table in `docs/index.md`. `ARCHITECTURE.md` updated and its tree regenerated. Two stale lines there were fixed on the way: the customer lookup (Portal Users, not Contact Email, since spec 003) and `src/data/` (no longer planned).
  - Screenshots, light only, because the portal has no dark mode yet (`DOCS.md`): `schedule-laptop`, `schedule-visit-laptop`, `schedule-list-phone`, `schedule-calendar-phone`, `visit-phone` and `service-visit-desk`. Taken by `frontend/e2e/docs-screenshots-schedule.spec.ts`, which needs only the demo customer and a staff login (the existing screenshot spec needs `E2E_MULTI_*`).
  - Final checks: ruff clean; typecheck clean; Vitest 45 passed; backend 110 passed; full Playwright 42 passed, 14 skipped (they need `E2E_MULTI_*`, `E2E_NOCUSTOMER_*` or `E2E_SCREENSHOT_DIR`, which are not set), 1 failed: the photo test read the image width before the image had loaded. It now waits for the load, and `schedule.spec.ts` passes 11 of 11. The earlier flaky `access`, `customers` and `shell` failures did not come back.
  - Changed from the plan: no dark screenshots (no dark mode). The demo photos are plain colour blocks with the visit's name, because real garden photos cannot be published and Frappe reuses identical files.
- [x] Phase 7 (2026-11-28)
  - The List and Calendar toggle shows at every width. The left column shows the list with its filters, or the calendar with its legend, never both. From `lg` the page is the screen height and each column scrolls on its own (`overflow-y-auto`), so the page itself does not scroll.
  - Playwright: 2 new tests (one view at a time, with a refresh; the two columns scroll on their own and the page does not). The calendar tests now switch to Calendar first. `schedule.spec.ts` 13 passed.
- [x] Phase 8 (2026-11-28)
  - **Show more** is gone. A marker at the end of the list (`IntersectionObserver`) asks for the next page of past visits when it scrolls into view. It observes again after each page, so a page that does not fill the screen keeps loading. "Loading older visits…" shows while a page loads. Order is unchanged: **Coming up** first, next visit on top, then past visits newest first.
  - Vitest: the end in view asks for more; no more pages or a page loading does not. Playwright: the list starts with **Coming up**, has no Show more, and scrolling to the end requests the next page.
- [x] Phase 9 (2026-11-28)
  - `Company.custom_google_review_url` (Data, URL) as a fixture. `get_schedule_options` returns it as `reviewUrl` (`null` when blank). A completed visit ends with a **How did we do?** card and a **Rate us on Google** link that opens in a new tab (`rel="noopener noreferrer"`). Upcoming, skipped and rescheduled visits have no card. A star icon was added to `AppIcon`.
  - Set on `evergro.local` for the default Company `Evergro` to `https://g.page/r/CfVHT0_brpCKEBM/review`. Production needs the same value set by staff in Desk (**Company** > **Google review link**).
  - Tests: backend, the link comes from the default Company and is `null` when blank. Playwright: an upcoming visit has no card, a completed one links to the review page in a new tab. `schedule.spec.ts` 15 passed.
- [x] Phase 10 (2026-11-28)
  - `portal/overrides/subscription.py` (`EvergroSubscription`) and `override_doctype_class` in `hooks.py`. No other installed app overrides `Subscription`. Only `cancel_subscription` changes: both sides of the comparison are dates.
  - Test `test_subscription_override.py` failed first with `TypeError: '>=' not supported between instances of 'str' and 'datetime.date'`, then passed with the override.
  - Hand check in Desk as staff: **Actions** > **Cancel Subscription** > **Yes** on an active subscription now saves it as Cancelled with today's date (it failed before). The demo seed now uses the normal cancel instead of setting the status directly.
- Docs after Phases 7 to 10 (2026-11-28): the customer guide covers the List and Calendar switch on a laptop, the columns scrolling on their own, older visits loading by themselves and **Rate us**. The staff guide covers the Google review link on the Company. Reference and `ARCHITECTURE.md` cover `reviewUrl`, the new field and the `Subscription` override. The laptop screenshots were retaken (List, and Calendar with a completed visit), and `visit-phone` now shows the **Rate us** card. Final checks: ruff clean, typecheck clean, Vitest 46 passed, backend 112 passed, full Playwright 47 passed and 14 skipped (they need logins that are not set).
- [x] Phase 11 (2026-11-28)
  - The heading sits above both columns. The switch and, in List, the filters are one sticky block at the top of the left column on a desktop and at the top of the screen on a phone, with a soft fade under it. Filters moved out of the list block into that sticky block.
  - Scrollers: `.quiet-scroll` in `index.css` is a thin scrollbar that shows only on hover, and on a desktop each column ends in a short fade. A first try clipped the cards' shadows at the scroller edges, which drew faint boxes around each column; the scrollers now have room for the shadows (negative margin and matching padding, wider gap), and the sticky bar spans the full width.
  - New token `--color-page` (Tailwind `page`) for the page background, used by the sticky bar instead of a hard-coded colour.
  - Account (spec 007's screen): on a laptop the options card now has space below the profile. Phones already had it through the current customer box.
  - Playwright: 3 new tests (heading above both columns and the sticky switch and filters on a laptop; sticky on a phone). `schedule.spec.ts` 17 passed. Screenshots retaken.
- 2026-12-06: Fix: a subscription with one service and an add-on plan (no package) refused a visit with no **Service** ("has no plan for the service None"), by hand and from the daily job, which sets none. A blank service is now the one item that is not in **Offer Add-ons**; the budget counts that item's rows, as when staff pick it. Two services without a package still need one picked.
