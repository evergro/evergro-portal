# Skip and reschedule visits

Date: 2026-12-03
Status: **Done** on `feat/042-skip-and-reschedule-visits` (2026-12-03). Spec 044 adds the push in `notify_reschedule_answered`.

## Problem

A customer who will be away, or who has a party on the lawn, must phone the office to stop or move a visit. Staff then edit the visit by hand and the customer never sees whether the change was made.

## Goal

On Schedule and on a visit, a customer can skip an upcoming visit (they forfeit it, the price does not change, the crew does not come) and ask to move it to another weekday in the next two weeks. Staff see every request at once (a ToDo each, the visit's state in Desk, and a Raven channel when Raven is installed), accept or decline it in Desk, and the customer sees "Waiting for us to confirm", then the new date or the reason it could not move.

## Decisions

The owner's answers of 2026-12-03 are binding and are not re-decided here: skip any time before the visit, reschedule up to 48 hours before, to any weekday (Mon to Fri) in the next 14 days with an optional note, staff accept or decline with a reason, a ToDo for every user who may accept, the visit's status in Desk, and a Raven channel **Skip and reschedule requests** when Raven is installed. Decisions taken by the build agent are also rows 149 and up in [the decisions file](../decisions-2026-12-02.md).

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Doctype | The existing `Service Visit` (spec 006) holds the request. No request doctype: a visit has at most one open request, and its fields sit next to the date they change. The alert is the standard `ToDo`, the customer's answer the standard `Notification Log` |
| 2 | Skip | Sets `status` to `Skipped`, `reason` to "You chose to skip this visit. The crew will not come and your price does not change." and `customer_request` to `Skipped by customer`. Nothing on the subscription or invoice changes. A skipped visit cannot be undone from the portal (phone the office) |
| 3 | When a visit starts | `scheduled_date` at `window_start`, or at 00:00 when the visit has no window. Times are the site's time zone (Africa/Johannesburg) |
| 4 | Cut-offs | `skip_cut_off_hours` (Int, 0) and `reschedule_cut_off_hours` (Int, 48) on `Evergro Portal Settings`. Skip is allowed while now is before the start minus the skip cut-off; reschedule while now is at or before the start minus the reschedule cut-off. Only an `Upcoming` visit can be skipped or moved |
| 5 | Reschedule dates | Every Monday to Friday from tomorrow to today plus `reschedule_window_days` (Int, 14), leaving out the visit's own date and any day on which the customer already has an Upcoming visit. The server sends the list with the visit, so the phone and the server agree |
| 6 | Pending request | `customer_request` = `Reschedule requested`, `requested_date`, `request_note` (optional, up to 500 characters). The visit stays `Upcoming` on its original date until staff accept: if nobody answers, the crew comes as planned. One open request per visit; a declined visit can be asked again |
| 7 | Status in Desk | `customer_request` is a Select on the visit (`Skipped by customer`, `Reschedule requested`, `Reschedule accepted`, `Reschedule declined`), in the list view and standard filter. The Desk list colours a visit with an open request orange (**Reschedule requested**). `status` keeps its four values, because the route list, Home, reminders and the zone tools all read `Upcoming` and a visit waiting for an answer still goes ahead |
| 8 | Accept | Staff press **Accept reschedule** on the visit in Desk. A new `Upcoming` visit is made on the requested date with the same customer, property, subscription, service, window and crew. The original becomes `Rescheduled` with `rescheduled_to` the new visit and the reason "Moved to <date> at your request." (spec 006 Decision 3). A requested date that has passed must be declined |
| 9 | Decline | Staff press **Decline reschedule**, give a reason (required). The visit stays `Upcoming`, `customer_request` becomes `Reschedule declined` and `decline_reason` is shown to the customer |
| 10 | Who may accept | Every role with write permission on `Service Visit` (DocPerm and Custom DocPerm). Today that is System Manager. A role added with write in Role Permissions Manager gets the ToDos and the buttons with no code change. Accept and decline check write permission on the visit |
| 11 | Alerts | A `ToDo` for every enabled system user holding such a role, for a skip and for a request, linked to the visit. The request's ToDos close when it is answered; a skip's ToDo is for information and staff close it |
| 12 | Raven | When `raven` is in the site's installed apps: a Raven Bot **Evergro Portal** posts every skip and request to the private channel **Skip and reschedule requests** (Raven stores it as `skip-and-reschedule-requests`) in the site's first Raven workspace, made (Public, **Evergro**) when the site has none. The channel is made when missing, and every accepting user who is a Raven User is added on each post. A Raven failure is logged and never stops the skip or request: the ToDos are the alert that must not fail |
| 13 | Customer's answer | When staff answer, `notify_reschedule_answered(visit)` in `portal/services/visit_changes.py` writes a `Notification Log` (type Alert, so Frappe sends no email) for each portal login of the customer. Spec 044 adds the push in that function and lists the logs |
| 14 | Visit scheduler | The daily job (spec 021) counts a week as taken by any visit, so a visit moved into a later week would stop that week's own visit. Visits that are the new visit of a reschedule no longer take a week |
| 15 | Counting | A skipped visit is not `Upcoming`, so it is already out of the route list, the reminder push, Home's next visit, the rollout report and the zone change. The visit budget (spec 006) stays on the visit for staff reports and is never shown to the customer |
| 16 | Portal UI | The visit detail ends with a **Change this visit** card with **Skip this visit** and **Ask to move it** when allowed, and a line saying why not when only skip is allowed ("Moves need 48 hours' notice"). Skip asks for confirmation in a dialog. Ask to move opens a dialog with the dates as buttons (weekday and date) and an optional note. A pending request shows "Waiting for us to confirm" with the date asked for; a declined one shows the reason. The list card shows `Skipped` as before and a small "Move asked" tag while a request waits |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Service Visit` | Ours (spec 006) | The visit that is skipped or moved | `customer_request` (Select), `requested_date` (Date), `request_note` (Small Text), `decline_reason` (Small Text). `Maintenance Visit` was rejected in spec 006; a separate request doctype would duplicate the visit's customer and date and need its own permissions. `Comment` and `Version` cannot hold a requested date that code reads |
| `Evergro Portal Settings` | Ours | The cut-offs and window | `skip_cut_off_hours` (Int, 0), `reschedule_cut_off_hours` (Int, 48), `reschedule_window_days` (Int, 14). No standard setting holds them |
| `ToDo` | Standard | The alert for each accepting user | None |
| `Notification Log` | Standard | The customer's answer, read by spec 044 | None |
| `Raven Bot`, `Raven Workspace`, `Raven Channel`, `Raven Channel Member`, `Raven Message` | Raven's | The channel post when Raven is installed | Records only: the bot **Evergro Portal**, the channel, its members, the messages |

## Data

- `Service Visit`: the four fields above, in a **Customer request** section of the Details tab, shown only when `customer_request` is set. `customer_request` is in the list view and a standard filter.
- `Evergro Portal Settings`: section **Skip and reschedule** with the three settings.
- The `Visit` type gains `canSkip`, `canReschedule`, `rescheduleDates` (`{ isoDate, label }[]`, empty unless `canReschedule`) and `request` (`{ state, requestedDate, note, declineReason }` or null). Every key is always sent.
- API (`portal.api.portal`): `skip_visit(visit_id)`, `request_reschedule(visit_id, date, note=None)`, both POST, both return the visit. Staff (`portal.api.staff`): `accept_reschedule(visit)`, `decline_reschedule(visit, reason)`.

## Phases

### Phase 0: check the facts

- Build: nothing. Read `Service Visit`, the visit scheduler, the route list, Home, push, rollout and zone code for what reads `status`; who has write on `Service Visit`; Raven's doctypes on dev; Notification Log's email rule.
- Check automatically: none.
- Check by hand: write the answers in Progress.

### Phase 1: skip, with ToDos

- Build: the settings, `customer_request` and the skip fields, `portal/services/visit_changes.py` (start time, cut-offs, skip, accepting users, ToDos), `skip_visit`, the serializer keys, `useSkipVisit`, the **Change this visit** card and the skip dialog, the Desk list indicator.
- Check automatically: backend tests for the cut-off (before, at, after, no window), skip of a non-Upcoming visit, another customer's visit, a ToDo for each accepting user and none for a customer; Vitest for the card states; Playwright: skip a visit on a laptop and see Skipped in the detail and the list.
- Check by hand: skip a visit on `evergro.local` at 1280 and 414 px; see the ToDos in Desk.

### Phase 2: reschedule request, accept and decline

- Build: the request fields, `request_reschedule`, the dates list, accept and decline (staff API and Desk buttons), `notify_reschedule_answered` with the Notification Log, the scheduler change, the request dialog and the pending and declined states in the portal.
- Check automatically: backend tests for the dates (weekdays only, window, own date and taken days left out), the 48-hour cut-off, a date outside the list, a second request while one waits, accept (new visit, original Rescheduled, ToDos closed, a Notification Log), decline needs a reason, the scheduler ignores a moved visit's week; Playwright: request a move, staff accept in Desk, the customer sees the new date.
- Check by hand: request, accept and decline on `evergro.local`; the Desk buttons and the list colour.

### Phase 3: Raven

- Build: the Raven post behind the installed-app check.
- Check automatically: backend tests that a skip posts one message to the channel, the channel is made once, accepting Raven Users are members, and with Raven treated as not installed nothing is posted and the skip still works.
- Check by hand: the message in Raven on `evergro.local`.

### Phase 4: docs and screenshots

- Build: the customer guide, the staff guide, reference, `data-model.md`, screenshots.
- Check automatically: ruff, typecheck, Vitest, the targeted backend modules, the schedule Playwright tests.
- Check by hand: look at every screenshot at 1280, 1440 and 414 px.

## Tests

- Backend: `portal/tests/test_visit_changes.py`, `test_visit_schedule.py` (moved visit).
- Vitest: `VisitChangeCard.test.ts`.
- Playwright: `e2e/visit-changes.spec.ts` (skip; request then accept in Desk).

## Out of scope

- The push for "Reschedule answered" and the in-app notification list (spec 044, which calls `notify_reschedule_answered`).
- Undoing a skip from the portal, credits or refunds for a skipped visit, limits on how many visits a customer may skip.
- Staff moving visits on their own (they edit the visit as before, spec 006).
- Picking a time window for the new date.

## Open questions

None. Assumed decisions are in the decisions file (rows 149 and up).

## Progress

- 2026-12-03: Spec written.
- [x] Phase 0 (2026-12-03)
  - What reads `status`: the route list (`route_zones.py`), Home's next visit and notices (`home.py`), the reminder push (`push.py`), the rollout report, the zone change and zone properties all filter `Upcoming`, so a skipped visit drops out of each with no change (Decision 15). The visit job (`visit_schedule.py`) counts any visit in a week, which would let a moved visit cancel the next week's own visit (Decision 14).
  - Write on `Service Visit`: System Manager only (no Custom DocPerm). Enabled System Managers on dev: 8 users including Administrator, so every alert goes to more than one person.
  - Raven 3.2.0 is installed on `evergro.local` and `test-portal.local`, with no workspace, channel or bot on either. Raven makes the session user a member of a new workspace (`create_member_for_owner`) and of a new channel; during a customer's request the session user is the customer, so the workspace and channel are made by an `after_migrate` hook as Administrator (decision 155). Raven Channel names are stored lower case with dashes, and named `<workspace>-<channel>`.
  - `Notification Log` of type Alert sends no Frappe email (`get_skip_email_types`).
  - The site time zone is Africa/Johannesburg.
- [x] Phases 1 to 3 (2026-12-03), committed together: the skip, the request and the Raven post share `visit_changes.py`, `visit_change_alerts.py` and the same API and card, so a skip-only commit would have been undone by the next one.
  - Data: the four `Service Visit` fields and the three settings were added in one change (with patch `set_visit_change_defaults` for saved settings). `service_visit_list.js` colours an open request orange.
  - Backend: `portal/services/visit_changes.py` (start, cut-offs, dates, skip, request, accept, decline, `notify_reschedule_answered`), `visit_change_alerts.py` (accepting users, ToDos), `visit_change_raven.py` (bot, workspace, channel, post). API `skip_visit`, `request_reschedule` (customer, ownership checked) and `accept_reschedule`, `decline_reschedule` (staff, write permission). `get_visit` adds `canSkip`, `canReschedule`, `rescheduleDates` and `request`.
  - Desk: **Accept reschedule** (confirm) and **Decline reschedule** (reason prompt) on a visit with an open request, with an orange headline.
  - Portal: `VisitChangeCard.vue` in the visit detail (both sizes), the skip confirmation and the move dialog (dates as buttons, optional note). A waiting request shows "Waiting for us to confirm" with the date asked for, and the list card a "Move asked" tag. A skip by the customer titles the reason "You skipped this visit". `changedVisit` in `useVisits.ts` updates the list, the calendar and the visit after a change.
  - Changed from the plan: `ConfirmDialog` is teleported to `body`; inside the Schedule detail column its overlay could not be clicked (found by the Playwright skip test, decision 157). The e2e customer is its own (`E2E Changes Customer`, `portal/tests/e2e_visit_changes_seed.py`) so the schedule tests' data is untouched.
  - Tests: `test_visit_changes.py` 19 passed (skip, cut-offs with a fixed clock at exactly 48 hours and one minute more, dates, request, accept, decline, a customer cannot answer, Raven post, set up twice, no Raven). `test_visit_schedule.py` 12 passed; with the scheduler change reverted the new test fails. `test_visits_api`, `test_home`, `test_api_guard` pass with the new keys. Vitest 226 passed (new `VisitChangeCard.test.ts`, 6). Typecheck clean. Playwright `visit-changes.spec.ts` 2 passed and `schedule.spec.ts` 17 passed. On dev, Raven shows both posts from the bot.
- [x] Phase 4 (2026-12-03)
  - Screens checked from `e2e/docs-screenshots-visit-changes.spec.ts` (walk-through copies in `~/frappe-bench/.claude/walkthrough/2026-12-03-042/`): the visit with **Change this visit** at 1280 and 1440 px, at 414 px, the skip question, the skipped visit, the move dialog at 1280 and 414 px, waiting at both sizes, declined at both sizes, and in Desk the list with the orange **Reschedule requested**, the visit with the two buttons and the decline prompt. Light only: the portal has no dark mode (`DOCS.md`).
  - Fixed after looking: the list tag said "Move asked · Tuesday 8 December" and wrapped onto two lines in the card, so it now says **Move asked** (the date is on the visit); the card's intro no longer offers a move when only skip is left.
  - Not checked in WebKit: it cannot start on this server. The owner should open on the iPhone: a visit's **Change this visit**, the skip question and the **Move this visit** window (a long list of dates in a frappe-ui Dialog).
  - Docs: `see-your-visits.md` section 7, `add-a-service-visit.md` section 5, `reference/api.md`, `reference/doctypes.md`, six screenshots in `docs/images/guides/`.
