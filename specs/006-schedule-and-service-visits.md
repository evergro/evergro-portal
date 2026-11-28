# Schedule and service visits

Date: 2026-11-23
Status: **Draft.** Revised 2026-11-28 with the owner. Creates the `Service Visit` doctype. Home (005) and the crew app depend on it.

## Problem

Schedule has a calendar and a list, and a detail screen for each visit, but the calendar is hard-coded to one June and nothing stores visits. A visit also has no link to what the customer pays for, so the office cannot tell whether a visit earned its time.

## Goal

A customer sees their visits in a month calendar and in a filtered list, and reads what was done on any visit. On a desktop the details load beside the list, never on another page. Staff and the crew app can compare the hours a visit was budgeted with the hours it took.

## What the mockup does

- `ScheduleView`: Calendar and List toggle, a hard-coded 30-day month, dot colours by status, the visit opens inline and then on a separate page (`VisitDetailView`).
- Status values: `Completed`, `Skipped`, `Rescheduled`, `Upcoming`. Arrival and finish times and before and after photos on the detail.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Doctype | New `Service Visit` (confirmed 2026-11-27) with children `Service Visit Task` and `Service Visit Crew Member`. `Maintenance Visit` was rejected: it has no link to the plan and price, no budgeted hours and no crew split |
| 2 | Status | `Upcoming`, `In Progress`, `Completed`. No `Skipped` or `Rescheduled`. The mockup values `Skipped` and `Rescheduled` go, so do `reason`, `rescheduled_to` and the "New date" notice. A visit that moves is edited to its new date by staff |
| 3 | No photos, no arrival and finish times | Removed from the doctype, the type and the screens. The crew records hours worked for each person instead (Decision 6) |
| 4 | Budgeted hours | `budgeted_hours = visit_revenue / target_rate`. `visit_revenue` is the price of one visit: the plan's `cost` times its quantity, divided by the plan's `custom_visits_per_month`. Example: R800 a month, 4 weekly visits, R200 a visit. At a target of R200 an hour that is 1 hour. Confirmed 2026-11-28 |
| 5 | Target rate | `custom_target_hourly_rate` on `Item` (the service). If blank, `default_target_rate` on the single `Service Visit Settings`. If both are blank, saving stops with an error that names both fields. The rate used is copied onto the visit as `target_rate`, so later changes to the Item do not rewrite history |
| 6 | Crew split | The `crew` table has one row for each person on the visit. `allocated_hours = budgeted_hours / number of rows`. Two people on a 1 hour budget get 30 minutes each. The field app fills `actual_hours` for each row |
| 7 | Efficiency | Stored on the visit when it saves: `actual_man_hours` (sum of `actual_hours`), `hours_variance` (budgeted minus actual) and `revenue_per_man_hour` (revenue divided by actual hours, blank while actual is 0). Customers never see budget, rate or efficiency fields. Staff read them in Desk list and report view. A dedicated report is a later spec |
| 8 | Who writes visits | Staff in Desk for now, and the crew app later (`evergro_field`). Both apps use the doctype, so it follows the global shared-doctype rule: the portal creates it only if it does not exist, and if it exists without a field the portal needs, install stops with an error that names the field. The same rule covers `Service Visit Settings` |
| 9 | Desktop layout | Two columns from the `lg` breakpoint (1024 px). Left: calendar on top and the filtered list below. Right: the visit details. Picking a visit from the calendar or the list loads it on the right and puts its id in the URL (`/portal/schedule/<id>`), so a refresh keeps it. There is no inline preview and no separate page. With no id in the URL the next upcoming visit (else the latest) is selected |
| 10 | Mobile layout | Below `lg` there is one column with a Calendar and List toggle. A visit opens full screen at the same URL, with the parent Back (spec 004). The same components serve both sizes, only CSS changes |
| 11 | Calendar | A real month grid. Today is highlighted. A **Today** button jumps back to the current month and selects today. A month picker and a year picker (`frappe-ui` `Select`) plus previous and next arrows. The earliest month is the month the customer joined (`Customer.creation`) or their first visit, whichever is earlier. The latest month is the month of the last visit, or next month if that is later. The chosen month is in the URL (`?month=2026-11`) |
| 12 | Dot legend | Shown under the calendar only, never above the list. Colours: green `Completed`, accent `In Progress`, grey `Upcoming` |
| 13 | Hover and selection | One state for each cell: rest, hover (soft background, only on a day with a visit), today (outline ring), selected (solid primary, white text, and the dot gets a white ring). Selected does not change on hover. A day with no visit has no hover and a default cursor. Today and selected can both apply |
| 14 | List filters | Status (`All`, `Upcoming`, `Completed`), Service, and Year. Built with `frappe-ui` `TabButtons` and `Select`. The list shows all months, grouped by month, upcoming soonest first and past visits newest first, and loads more on request. Filters are in the URL (`?status=Completed&service=...&year=2026`) |
| 15 | Range and paging | `get_visits(month, status, service, year, start, page_length)`. The calendar passes `month`. The list passes the filters and `start` |
| 16 | Customer-visible fields | Date, window, service, property, status, tasks, summary, notes and the team's first names. Nothing else |

## Data

Full fields are in `data-model.md`. This spec adds `Service Visit`, `Service Visit Task`, `Service Visit Crew Member`, `Service Visit Settings`, and two custom fields: `Item.custom_target_hourly_rate` and `Subscription Plan.custom_visits_per_month` (moved here from spec 008, because the budget needs it).

The `Visit` type in `src/types/index.ts` becomes:

```ts
export type VisitStatus = "Upcoming" | "In Progress" | "Completed";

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
  summary?: string;
  notes?: string;
  tasks: string[];
  team: string[];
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

Budget maths lives in the `ServiceVisit` controller (`validate`), in one small service class `VisitBudget` so the crew app gets the same result. Frontend data goes through composables in `src/data/`: `useScheduleOptions`, `useVisits(filters)` and `useVisit(id)`, all `createResource`.

## Phases

### Phase 0: facts

- Check `Service Visit` does not already exist (for example from `evergro_field`). Check how the crew records visits today (Connecteam, notes, nothing). Write it here.
- Read a real `Subscription` and its `Subscription Plan` rows: is `cost` per billing period, and can a subscription hold several plans? Decide how `visit_revenue` is picked when it does. Billing interval other than one month is refused with a clear error.
- Confirm `Employee` is available on `evergro.local` for the crew link.
- Confirm `frappe-ui` 1.2.0 has what we use (`Select`, `TabButtons`, `FormControl`, `Avatar`). It has no calendar component, so the month grid stays custom.
- Reproduce the calendar hover problem at 390 px and 1280 px with `agent-browser` and write down which classes cause it.
- Update `Visit` and the mock data in `src/types/index.ts` and `mockApi.ts` to the new shape, so the build stays green.

### Phase 1: the doctype and the budget

- Create the four doctypes and the two custom fields (fixtures). Validation: `window_end` after `window_start`; crew rows must be distinct people; budget fields computed as Decisions 4 to 7 say. No budget error stops a visit with no `subscription` (those fields stay blank).
- Backend tests: R800 a month with 4 visits and a R200 target gives 1 hour; two crew give 0.5 each; three give a third each; the Item rate beats the default; blank rate gives the named error; changing the Item rate does not change a saved visit; variance and revenue per man-hour. Mutation check: change the divisor and watch the test fail.
- Hand check: create a visit in Desk for a customer with a weekly plan and watch the hours fill in as crew rows are added.

### Phase 2: list and the desktop detail panel

- `get_visits`, `get_visit` and `get_schedule_options`, all checking ownership. `useVisits`, `useVisit`, `useScheduleOptions`. `ScheduleView` becomes one view with the list on the left and the detail on the right from `lg`, and the list then the full-screen detail below it. `VisitDetailView` becomes a `VisitDetail` component that both use. The hard-coded month goes.
- Backend tests: month filter, empty result, only own visits, another customer's id gives "not found", bad month text gives a clear error, paging. Vitest: the list groups by month. Playwright: open a visit at 1280 px and see the URL change without leaving the page, refresh and keep it; open one at 390 px and get the full-screen detail with Back.
- Hand check: both sizes.

### Phase 3: list filters

- Status, Service and Year filters with their URL parameters. Load more.
- Backend tests: each filter alone and together. Playwright: filter, refresh, filters stay.

### Phase 4: calendar

- Month grid, Today button, month and year pickers, arrows, the earliest and latest month from `get_schedule_options`, the hover rules in Decision 13, the legend under the grid only. Clicking a marked day selects its visit.
- Vitest: the grid for a 28-day, 31-day and leap-year February, weeks starting on Monday, the earliest and latest month limits, and the status to dot colour map. Playwright: go to the joining month, press Today, change year, refresh, keep the month.
- Hand check: hover each state at both sizes in light and dark, and compare with the Phase 0 screenshot.

### Phase 5: permissions and docs

- Add the `has_permission` hook. Backend test: the customer's user can read their visit and cannot read another's.
- Light and dark screenshots for `docs/`, for both the desktop two-column view and the mobile view. Update `ARCHITECTURE.md` and run `python3 scripts/generate_tree.py --write`.

## Tests

- Backend: `portal/tests/test_service_visit.py` (doctype and budget), `test_visits_api.py`.
- Vitest: calendar grid and colour map, list grouping.
- Playwright: `e2e/schedule.spec.ts`.

## Out of scope

- Customers rescheduling, skipping or cancelling. That needs rules (one week notice) and its own spec.
- Before and after photos and arrival and finish times.
- Creating visits from the subscription automatically.
- The crew app, and a Desk efficiency report.

## Open questions

1. Should visits be generated from each Subscription automatically (one for each week)? Default: no, staff or the crew app create them for now.
2. Does a visit that does not happen need a status (for example `Cancelled`) so it stays in the records? Default: no, staff edit the date or delete the visit.

## Progress

- [ ] Phase 0
- [ ] Phase 1
- [ ] Phase 2
- [ ] Phase 3
- [ ] Phase 4
- [ ] Phase 5
