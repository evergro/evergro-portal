# Visits are never deleted, and a plan brings its tasks

Date: 2026-12-06
Status: **Done** (2026-12-06): squash merged into local `main`; the owner checks it after.

## Problem

The app deletes Service Visits when a property changes zone, and a visit's date can be edited in place, so the history of what was planned is lost. A visit also starts with no tasks, so the crew sees a blank checklist whatever the customer pays for.

## Goal

- Nothing in the app deletes a Service Visit. A skipped visit is marked Skipped. A moved visit is marked Rescheduled and a new visit with the same information is made on the new date. Staff cannot delete a visit that has had activity.
- A visit's date never changes once it is saved. Moving it is always "mark the old one Rescheduled, make a new one".
- A new visit fills its tasks from the subscription's plan: each plan item brings its own task lines, so a plan without the pavement weed control add-on gets no weed control task.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where task lines live | A custom Table field `custom_visit_tasks` on `Item`, using the existing child doctype `Service Visit Task` (one `task` text per row). No new doctype. Nothing standard holds a checklist per item: `Item.description` is printed on quotes and invoices, and a `Product Bundle Item` only lists the package's children |
| 2 | Which items count | The items of the subscription's plan rows. The plan rows are already one per service (lawn slice, hard surface blowing, beds, GreenCare, add-ons), so no Product Bundle is expanded: a slice or add-on the customer did not buy has no row and brings nothing. The package item itself carries what the bundle includes with no price (green waste) |
| 3 | Frequency | A row billed at the subscription's visit frequency (its largest `custom_visits_per_month`) brings its tasks to every visit. A row billed less often (GreenCare, the monthly add-ons: 1 a month) brings them only to the first visit of each calendar month that is Upcoming or Completed. A skipped first visit does not lose them: the next live visit of the month takes them |
| 4 | When tasks are filled | When a visit is saved new with no tasks and a subscription: by the daily job, the remake after a zone change, and a visit made by hand in Desk. A copy made by a reschedule keeps the original's tasks. A visit saved with tasks keeps them |
| 5 | A changed plan | When a Subscription is saved, its Upcoming visits dated today or later get their tasks worked out again. Completed, Skipped and Rescheduled visits, and past ones, are never touched. A change to an Item's own task lines reaches future visits at the next plan save or the patch, not at once |
| 6 | Dates are fixed | `scheduled_date` cannot change on a saved visit (server rule, and read only in Desk). Staff move a visit with the **Reschedule** button, which uses the same code as accepting a customer's request |
| 7 | Identical information | The new visit copies customer, address, subscription, service, window, crew, notes, team note, tasks and the budget snapshot (revenue, target rate, budgeted hours). It does not copy the outcome (arrival, finish, summary, photos, reason), the status (Upcoming) or the customer request |
| 8 | Zone change | The old untouched visits after the notice date become **Rescheduled** (reason: moved to the new route day), each pointing at the nearest new visit by date. The new visits are made by the normal scheduler, which ignores those old visits when it looks for a week that already has a visit. No new status: Rescheduled is what happened, and the portal already shows "Moved to" with the new date |
| 9 | Deleting | `on_trash` refuses a visit that is not Upcoming, or has an arrival, a photo, crew hours, a pending request, or is the target of another visit's `rescheduled_to`. A new, untouched Upcoming visit made by mistake may still be deleted by a System Manager. The app's own code never deletes one. The merged fix for reused numbers stays |
| 10 | Seeded task lines | Patch `seed_visit_tasks`, safe to run twice, fills the items that have none (never overwrites staff's edits): lawn slices "Mowing and edging"; `SVC-PAVE` "Hard surface blowing"; `SVC-BEDS` "Garden bed turning and weeding"; the `PKG-*` packages "Green waste removal, up to 200 kg"; GreenCare "Fertiliser and aeration"; `SRV-PAVE-WEED-ADDON` "Pavement weed control"; poop scoop and pool skim add-ons "Dog waste scoop" and "Pool surface skim" (the bundle item both). Names come from specs 025 and 038; production items missing here are skipped, not made |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Service Visit` | Ours | The visit | None. Date read only once saved, delete rule |
| `Service Visit Task` | Ours | One task line | Now also the child of `Item` |
| `Item` | Standard | Holds the task lines | `custom_visit_tasks` (Table, Service Visit Task), see Decision 1 |
| `Subscription`, `Subscription Plan` | Standard | The plan rows tell which items count | None |

## Data

Custom field `Item-custom_visit_tasks` in the fixtures. Patch `portal.patches.seed_visit_tasks`. Listed in `data-model.md`.

## Phases

### Phase 1: a plan fills a new visit's tasks

- Build: the field, `portal/services/visit_tasks.py`, the call from `ServiceVisit.validate`, the seed patch.
- Check automatically: a plan with the weed add-on gets the weed task and one without does not; monthly rows only on the first live visit of a month; a visit made with tasks keeps them; the patch twice.
- Check by hand: Desk, a new Service Visit on a package subscription, tasks table filled.

### Phase 2: a changed plan changes future visits

- Build: `Subscription` on_update refresh; the patch refreshes running subscriptions.
- Check automatically: an Upcoming future visit changes, a Completed one and a past one do not.
- Check by hand: remove the add-on from a subscription in Desk, open its next visit.

### Phase 3: dates are fixed, a move is a new visit

- Build: the date lock, a shared `move_visit` used by `accept` and a Desk **Reschedule** button (`portal.api.staff.reschedule_visit`), the full copy.
- Check automatically: editing the date throws; the copy has every listed field and not the outcome; the button's method needs write permission.
- Check by hand: Desk, Reschedule on an Upcoming visit.

### Phase 4: nothing is deleted

- Build: zone change marks Rescheduled instead of deleting; the scheduler's `replacing` list; the `on_trash` rule.
- Check automatically: after a zone change no visit is gone, the old ones are Rescheduled and linked; a visit with activity cannot be deleted.
- Check by hand: change an address's zone on `evergro.local`, look at the customer's Schedule and Home.

### Phase 5: docs and screenshots

- Build: guides, reference, data model, screenshots of the Schedule and the Desk form, light and dark.

## Tests

- Unit: each rule above, failing first. Backend on `test-portal.local`.
- Playwright: the Schedule shows a Skipped and a Rescheduled visit with its new date.

## Out of scope

- Task ticking by the crew (the crew app). A task per package option beyond the items above. Reverting a Skipped or Rescheduled visit.

## Open questions

None. Decisions 3, 5, 8 and 9 are assumed (the owner was away): the order of `decisions-*.md` is not changed.

## Progress

- 2026-12-06: Spec written.
- 2026-12-06: Phases 1 to 5 built. Changes from the plan: the Schedule's visit card said "What we did" with ticks for planned tasks, so it now says "What we'll do" (grey) on an Upcoming visit and shows no tasks on a Skipped or Rescheduled one. The scheduler counts a visit moved onto a day of the schedule as that week's visit (needed so a zone change does not get a second visit from the daily job). The old on_trash "cancelled" branch of spec 045 went: a visit with a waiting request can no longer be deleted. Desk has no dark screenshot: Desk follows its own theme setting, not the browser's, so the dark shots equal the light ones and were not kept. Legacy production plan items (SRV-MAINT-WEEKLY and the 15 old plans) have no task lines: nobody gave their scope, so those visits stay without tasks until staff fill **Visit tasks** on the item.
