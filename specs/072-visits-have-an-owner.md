# Visits have an owner

Date: 2026-12-22
Status: **Built on `feat/072-visits-have-an-owner` 2026-12-22, not merged or deployed.**

## Problem

Only a System Manager can change a Service Visit, so nobody in the office owns closing the day. A visit nobody closes stays **Upcoming** for ever: the customer sees it as still to come, on top of their schedule.

## Goal

A Dispatcher sees every visit that still needs closing, closes it or says why it did not happen, and is reminded at 17:30. A customer never sees a stale or false visit status.

## Decisions

All are defaults chosen by the build agent for the owner to change.

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Dispatcher role | A Desk role: read and write on Service Visit (no create, no delete), read on Route Zone, Customer and Address, and select only on Employee and Item. They cannot add a visit by hand |
| 2 | How the reads on standard doctypes are given | `frappe.permissions.add_permission` after a migrate, once. **Effect:** Frappe then keeps its own copy of the permissions of those doctypes (as the Role Permissions Manager does), so a later ERPNext change to them is not picked up |
| 3 | Prices on a visit | A Dispatcher sees the Budget section like other staff |
| 4 | Default window | 08:00 to 12:00, filled on new zones only. Existing zones stay blank until staff fill them |
| 5 | One time only | A zone has both a start and an end, or neither |
| 6 | A changed window | Fills Upcoming visits from today that have no time at all. A visit that has a window, copied earlier or set by hand, keeps it: the customer was told it |
| 7 | Which visits copy the window | Every new visit with no time: the daily job, a move, a zone change and one made by hand |
| 8 | Order of customer labels | Completed, Skipped, Rescheduled; then **The team arrived** (today, no finish: it is a fact, so it beats a hold); then **On hold**; then **We are confirming this visit**; then Upcoming |
| 9 | When a visit reads "confirming" | Its date is before today, or it is today with an arrival and a finish. A visit today with no arrival stays Upcoming all day, even after its window |
| 10 | A hold and past visits | A past visit reads On hold only when it was marked, or is dated on or after the day the hold started |
| 11 | Arrival recorded | The customer can no longer skip or move that visit |
| 12 | Where the list is | A report, **Visits to close**: Upcoming visits up to today, with tick boxes and two buttons, so the day is closed the same day. A report works out "today" on the server each time, which a saved list filter cannot |
| 13 | Did not happen | The visit becomes **Skipped** with the typed reason, which the customer reads. Moving it to a new day stays the **Reschedule** button |
| 14 | What customers are told | Only for visits dated today or yesterday: **Visit done**, or "we could not do your visit". Older visits close silently, however they are closed |
| 15 | Bulk Mark completed | Skips a visit that is no longer Upcoming, is dated after today, passed on hold, or has an unanswered request to move it. No arrival or finish time is made up |
| 16 | Reminder | 17:30, one open ToDo per Dispatcher, updated in place, closed when nothing is open. It lists today's and older Upcoming visits. Runs every day, weekends and public holidays too |
| 17 | No Dispatcher | The users who can write visits get the ToDo. Administrator does not count as a Dispatcher |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Role` | Standard | The Dispatcher | Record `Dispatcher` (fixture): no standard role means "owns the visits" |
| `Service Visit` | Ours | The visit | No new field. Dispatcher permission |
| `Route Zone` | Ours | The window a zone is worked in | `default_window_start`, `default_window_end` (Time): no standard doctype holds a time window for an area |
| `ToDo` | Standard | The 17:30 reminder | None |
| `Report` **Visits to close** | Ours | The list and its two actions | A report, not a doctype |
| `Customer`, `Address`, `Employee`, `Item` | Standard | Read to open a visit | None |

## Data

The two Route Zone fields and the role. No patch: existing zones must stay blank. Listed in `data-model.md`.

## Phases

1. Dispatcher role and permissions. Check: `test_dispatcher`. By hand: log in as a Dispatcher, open a visit.
2. Zone windows. Check: `test_zone_window`. By hand: set a zone's window and open its next visit.
3. Customer labels. Check: `test_visit_progress`, `visitProgress.test.ts`. By hand: the Schedule of a customer with a past unclosed visit.
4. Visits to close. Check: `test_visit_closing`. By hand: tick rows and close them.
5. 17:30 reminder. Check: `test_visit_reminder_todo`. By hand: run the job, read the ToDo.

## Tests

As in the phases.

## Out of scope

The capacity warning, a crew screen, photos, Issues, and a closed-at time.

## Open questions

1. Decisions 1 to 17 are assumed until the owner confirms them.

## Progress

- 2026-12-22: spec written.
- 2026-12-22: all five phases built. Changes from the plan: the zone list marks a zone **No time window** (no setup guide step); `reschedule_visit` no longer asks for a pricing staff role, only write on the visit, so a Dispatcher can use **Reschedule**; a ToDo form button opens the report. No customer capacity warning, crew screen, photos or Issues.
- Screenshots in `specs/assets/072/` are from `test-freepbx.local` with a dev server on port 8003. Not checked: production, v16, the scheduler running the 17:30 job itself (the function was called), emails and WhatsApp as delivered.
- 2026-12-22: merged main (spec 068). Its Visit done template no longer says "today", so the today-only WhatsApp rule was removed: WhatsApp follows the in-app message (today or yesterday). Full backend run on `test-freepbx.local`: 1480 tests, 4 failures, 5 errors, 2 skipped. The same nine tests fail on `main` on that site (add-on prices, pricing examples, plan pause, a public holiday date now past, Raven replies). Frontend: 342 tests and type check pass.
