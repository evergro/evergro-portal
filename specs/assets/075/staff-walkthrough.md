# Staff walkthrough, 22 December 2026

Desk walked on `evergro.local` as Dispatcher, Sales User, Sales Manager and System Manager, with records named "QA Office". Nothing was sent (email muted). Severity: high stops the work or is a security hole, medium misleads or blocks part of a role, low is cosmetic.

| Step | What happened | Severity | Fixed | Commit |
| :--- | :--- | :--- | :--- | :--- |
| 1 Dispatcher: accept a move, reschedule for rain | Refused with "no permission for Subscription Plan", so a Dispatcher could not move or save a subscription visit. A moved visit also lost its budget | High | Yes | 28d12f5 |
| 1 Skip or move request | Links or markup in the customer's note reached the staff ToDo and Raven post | High | Yes | b62a90d |
| 1 Visits to close | Listed customer codes only, while the 17:30 ToDo names the customers | Low | Yes | edec4b4, 4ca72f5 |
| 1 Today's visits | No single view showed today's visits with window and crew ([screenshot](visit-list-no-window-or-crew.webp)) | Medium | Yes, two columns on Visits to close | after this walk |
| 1 Sales User | No Evergro workspace; `/app/evergro` shows "Not permitted" ([screenshot](sales-user-no-workspace.webp)) | Medium | No (decide who gets it) | |
| 1 System Manager without sales roles | Visits to close, Portal Rollout, Properties by zone and the quote cards refuse | Low | No (role setup) | |
| 1 Dispatcher reach | Settings, invoices, subscriptions, users' records and prices are refused. The user list shows names (standard Frappe) | Low | No (Frappe) | |
| 2 Zones | New window 08:00 to 12:00, bad windows refused. Changing a window leaves planned visits on the old one without saying so | Low | No | |
| 3 Properties by zone | Would not open for sales roles without Subscription read | Medium | Yes | 522eb66 |
| 3 Create visits now, Make customer | JavaScript error after each. A cancelled or unpaid plan gave no reason | Medium | Yes | 7bb01c6 |
| 3 Missing for visits | Intro names what is missing ([screenshot](plan-missing-for-visits.webp)); the Create visits now error names only the first item | Low | No | |
| 3 Holidays, plan end | Holidays skipped, a second run makes nothing, ending a plan skips its visits | - | Works | |
| 3 Paused plan | Dates are in fields but the status stays Active with no banner | Low | No | |
| 4 Held visit opened by name | Nothing said it was on hold ([after](held-visit.webp)) | Medium | Yes | 3f8b16c |
| 4 Lifting the hold | The hold lifts after payment only when payment reminders are on (`frappe_paystack`); they are off for every company here | Medium | No (not portal) | |
| 5 Unfinished sign-ups | Reminder, cancel, staff-work ToDo and open payment all behave; second run changes nothing | - | Works | |
| 6 Which switches are off | Notification list shows Disabled. WhatsApp Notification opens only for Script Manager, so office roles cannot see its switches | Medium | No (`frappe_whatsapp`); guide corrected | |
| 6 Email in Desk and reply | The sent mail is right. In the composer the signature shows as a squashed table ([screenshot](reply-composer-signature.webp)) | Low | No (Desk editor) | |
| 6 Signatures | Every user's role line reads "Client Services", also managers and dispatchers | Low | No (check the wording) | |
| 6 Notifications, Email Templates, WhatsApp | All shipped Notifications and templates render with site records. WhatsApp button addresses carry this site's address, as the guide says | - | Works | |
| 7 Reports and scheduled jobs | All 17 jobs run twice: the second run changes nothing. The only Error Log entry came from blocking outbound requests for the test | - | Works | |

## Ideas, not built

A day board with window and crew; a Sales User workspace; a note on a zone when planned visits keep the old window; a "Paused until" banner on a Subscription.

## Not checked

Real email and WhatsApp delivery, the scheduler firing by itself, realtime updates (no socket server), Frappe v16, production.
