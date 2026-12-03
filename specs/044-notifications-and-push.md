# Notifications and push

Date: 2026-12-03
Status: **Done 2026-12-03** (Phases 1 to 4). A real push to a phone can only be checked on production https (see Progress).

## Problem

A customer learns that the crew comes tomorrow, that a visit is done, that staff answered a reschedule request or that an invoice is ready only by email or WhatsApp, and the portal has no place that lists what happened. Spec 036 made the portal installable, but its push was built on Frappe's relay, which needs Frappe Cloud credentials and was never switched on (spec 036 Phase 2 Blocked).

## Goal

A customer opens the bell in the portal and sees, at a glance, what happened lately (Today, This week, Earlier), with unread ones marked; a tap opens the exact screen. When the portal is installed on their phone, they can turn on push notifications once, and then get the same messages as a push, only for the kinds their notification settings allow, never twice for one event.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One source | Every customer message is a standard `Notification Log` row for each login (`Portal User`) of the customer. The bell's list reads those rows; the push is sent from the same row. Nothing else stores a notification |
| 2 | Which rows are ours | Each event has its own standard `Notification Type` record (fixture), for example **Visit Tomorrow**. The type tells the screen the icon and lets the list show only portal rows. All of them are in the `notification_skip_email_types` hook, so Frappe never emails a log: the customer's email settings (spec 011, 018) own email |
| 3 | No duplicates | A log is written once per login, type and record (`document_type`, `document_name`): a second run of the evening job, a second save of a done visit or a re-submitted payment adds nothing. A reschedule answer is the one exception: each answer is its own staff action and can happen twice on one visit (decline, ask again, decline) |
| 4 | Settings gate | The push obeys the **Push** channel of the customer's notification settings (spec 011) for the event's kind. The list always gets the row (it is a record of what happened, not an interruption), except offers: an offer row is written only for a customer who has promotions on in any channel, as the Home offer popup already does (spec 025) |
| 5 | Kind of each event | Visit tomorrow and a reschedule answer: **Visit reminders**. Visit done: **Visit completed**. Invoice issued and payment received: **Payment receipts and reminders**. A member offer: **Promotions**. A friend added and a friend turning active: **Referral updates** |
| 6 | Push | Our own Web Push (owner, 2026-12-03): VAPID keys made once on the server and stored on **Evergro Portal Settings** (the private key as a Password field, never logged or returned; the public key is public by design). Sent with `pywebpush` (new dependency, installs cleanly next to the bench's `cryptography` and `aiohttp`). A subscription the push service answers 404 or 410 for is deleted. Frappe's relay stays the later fallback, not built |
| 7 | Subscriptions | One `Web Push Subscription` row per browser (new doctype, see Doctypes), owned by the session user. Only the logged-in user can add or remove their own; staff read them in Desk |
| 8 | Asking | Never a browser prompt on load. When the portal runs installed (display-mode standalone, or iOS `navigator.standalone`) and push is not on yet, Home shows a **Turn on notifications** card once; its button asks the browser. Dismissing it is kept on that phone. In an iPhone Safari tab, the **Add Evergro to your home screen** card says notifications work only from the home-screen app |
| 9 | Switch | **Account** > **Notification settings** gets **Push notifications on this device** (a switch that subscribes or unsubscribes this browser) and a **Push** row with the five switches. Turning the device on the first time saves the push defaults (all on but promotions), so the screen shows what is stored |
| 10 | The list | `/portal/notifications` per the owner's mockup (`specs/assets/notification-ui-mockup.png`): an **N new** pill, **Mark all read**, groups **Today**, **This week**, **Earlier**, a coloured icon per type, bold title, unread dot, one-line body with the key facts, relative time. The latest 50 rows |
| 11 | Mobile | A bell with the unread count on Home's header row, beside the avatar, opens `/portal/notifications` (its own URL, Back to Home). The other tabs have no header row on a phone |
| 12 | Desktop | A bell in the side menu opens a panel that slides out beside the menu (not a page), in the theme's tokens. Escape, the close button or a click outside closes it. `/portal/notifications` opened on a desktop shows the same list as a page |
| 13 | Tap | Tapping a row marks it read and opens its screen (the log's standard `link` field). A push opens the same link with `?notification=<id>`, which marks that row read |
| 14 | Messages | Short title that says what happened, a body with the key fact (date, amount, address), the Evergro icon and badge, and the exact screen. See Data for the wording |
| 15 | Visit tomorrow time | A cron job at 17:00 site time (the evening before), so the message arrives when people plan tomorrow. Replaces spec 036's daily midnight job |
| 16 | Card check | A payment that pays no invoice (the R1 card check, an advance) gets no message: it would be noise |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Notification Log` | Standard (Frappe v15) | Every notification: `for_user`, `type`, `subject`, `email_content`, `link`, `document_type`, `document_name`, `read` | None. Frappe already limits it to its `for_user` (permission hooks) |
| `Notification Type` | Standard | The kind of a log | Records (fixture): **Visit Tomorrow**, **Visit Done**, **Visit Moved**, **Invoice Issued**, **Payment Received**, **Member Offer**, **Referral Added**, **Referral Active** |
| `Customer Notification Setting` | Ours (spec 011) | The Push channel row gates each push | None: spec 036 added the `Push` option |
| `Evergro Portal Settings` | Ours | The VAPID keys | `vapid_public_key` (Data, read only) and `vapid_private_key` (Password, read only) in a **Push notifications** section. No standard setting holds them: `Push Notification Settings` holds only the relay's API key and secret, and site config is not managed by a fixture or a patch |
| `Web Push Subscription` | **New** (ours) | One browser that allows push: `user` (Link User), `endpoint` (Small Text), `p256dh`, `auth` (Data), `user_agent` (Data) | Frappe v15 stores no Web Push subscription: `Push Notification Settings` and `frappe.push_notification` keep Firebase tokens on Frappe's relay, not on the site. `User` has no field for a list of browsers, and an endpoint is longer than a Data field. Name: a hash of the endpoint, so one browser is one row |
| `Service Visit`, `Sales Invoice`, `Payment Entry`, `Campaign`, `Customer Referral` | Standard and ours | The events | None |

## Data

- Fixture `Notification Type`: the eight types above; hook `notification_skip_email_types` lists them.
- `Evergro Portal Settings`: section **Push notifications** with `vapid_public_key`, `vapid_private_key`. Patch `make_vapid_keys` makes them when empty (safe twice).
- Doctype `Web Push Subscription` (module Evergro, System Manager only; the portal API writes it for the session user).
- Python dependency `pywebpush~=2.0` in `pyproject.toml`.

Messages (title, then body):

| Event | Title | Body | Opens |
| :--- | :--- | :--- | :--- |
| Visit tomorrow | We're coming tomorrow | Jake and Sipho arrive Tuesday 8 December, 08:00–10:00 at 12 Oak Street. | `/portal/schedule/<visit>` |
| Visit done | Visit completed | Jake and Sipho finished at 09:40. See the before and after photos. | `/portal/schedule/<visit>` |
| Reschedule accepted | Visit moved to Thursday 10 December | We moved your visit of Tuesday 8 December, as you asked. | the new visit |
| Reschedule declined | We couldn't move your visit | It stays on Tuesday 8 December. The crew is full that week. | the visit |
| Invoice issued | Invoice ready | Your December invoice is ready. Total R 1 250.00, due Tuesday 8 December. | `/portal/account/payments` |
| Payment received | Payment received | Thank you. We received R 1 250.00. | `/portal/account/payments/transactions` |
| Member offer | The campaign's headline | The campaign's offer text, or its reward | `/portal` (the offer popup) |
| Friend added | Thandi used your link | You get 10% off once they're a paying client. | `/portal/account/refer` |
| Friend active | Thandi is now a client | Your referral discount went up to 10%. | `/portal/account/refer` |

## Phases

### Phase 0: facts

- `evergro.local` runs Frappe 15.128: `Notification Log` has `title`, `link`, `type` (Link **Notification Type**), and Frappe's permission hooks limit a log to its `for_user`. `notification_skip_email_types` (Frappe sets **Alert**) stops a log's own email. `after_insert` publishes a realtime `notification` event. No Web Push subscription doctype exists in Frappe or the installed apps. `pywebpush 2.5.0` installs with `http_ece` and `py-vapid` only. `http://evergro.local` is not a secure context, so the browser cannot subscribe on dev (spec 036 Phase 0); a test send to a real push service is checked on production https later.

### Phase 1: the list

- Build: the Notification Type fixture and hook; `portal/services/customer_notifications.py` with `notify()` (Decision 1, 3) and the list, read and read-all; the reschedule answer (spec 042) moved onto `notify()`; API `get_notifications`, `mark_notification_read`, `mark_all_notifications_read`; the screen at `/portal/notifications`, the bell on Home (mobile) and in the side menu with the side panel (desktop).
- Check automatically: `test_customer_notifications` (the list holds only the session user's rows; another user's id is refused; read and read-all; dedupe); Vitest for the grouping and relative time; Playwright `notification-list.spec.ts` (list, mark read on tap, mark all, desktop panel opens and closes with Escape).
- Check by hand: a seeded customer at 414 px and 1280 and 1440 px.

### Phase 2: own Web Push

- Build: the doctype, the VAPID keys and patch, `portal/services/push.py` rewritten on `pywebpush` (send, delete expired); `notify()` pushes when the Push setting allows the kind; API `get_push_key`, `save_push_subscription`, `delete_push_subscription`; the service worker shows the icon and badge and opens the link; the device switch and the Push row on Notification settings; the Home card when installed; the iPhone line on the install card.
- Check automatically: `test_push` (keys made once and never returned; a push only when allowed; 410 deletes the subscription; a user cannot delete another's subscription); Vitest for when the Home card shows.
- Check by hand: Notification settings at 414 and 1280 px (the switch says why it is off on `http`); the Home card with a standalone display mode.

### Phase 3: the events

- Build: visit tomorrow (17:00 cron), visit done, invoice issued, payment received, member offer (daily), friend added, friend active (in the daily referral sync), each through `notify()` with the kind of Decision 5.
- Check automatically: one backend test per event, the settings gate and no duplicate on a second run.
- Check by hand: the walk-through customer's list shows each kind with its icon.

### Phase 4: docs

- Guide `docs/guides/notifications.md`, the reference entries, data model, screenshots.

## Tests

- Backend: `portal/tests/test_customer_notifications.py`, `portal/tests/test_push.py`, `portal/tests/test_notification_events.py`.
- Vitest: `notificationList.test.ts`, `pushPrompt.test.ts`.
- Playwright: `notification-list.spec.ts`.

## Out of scope

- The mockup's **How did we do?** (rate a visit) and **Ticket resolved** (support tickets): neither exists in the portal yet; each needs its own spec.
- Frappe's push relay (spec 036's first plan): the later fallback if our own push fails on a platform.
- Email or WhatsApp for these events: their senders are specs 011 and 018.
- Realtime updates of the list while it is open (it reloads on focus and when opened).
- App Store and Play Store apps.

## Open questions

None. Decisions taken without the owner are in `decisions-2026-12-02.md` (#167 onwards).

## Progress

- 2026-12-03: Spec written from the owner's review of 2026-12-03 (items 2 and 14, the push answers) and the mockup.
- 2026-12-03, Phase 0: facts as written above. Production was not read (the SSH check was refused to this agent); production builds Frappe `version-15` fresh on each deploy, so it gets the same `Notification Log` fields and `Notification Type` as dev.
- 2026-12-03, Phases 1 to 3 built together in one commit (the push and the events all go through `notify()`, so the list could not be tested apart from them without a stub). Built: the eight Notification Types (fixture and `notification_skip_email_types`), `customer_notifications.py` (notify, list, read, read all), `push.py` rewritten on `pywebpush` with the VAPID keys (patch `make_vapid_keys`), the `Web Push Subscription` doctype, `notification_events.py` (seven events), spec 042's reschedule answer moved onto `notify()` (type **Visit Moved** instead of Alert), API `get_notifications`, `mark_notification_read`, `mark_all_notifications_read`, `get_push_status`, `save_push_subscription`, `delete_push_subscription`; the list page, the bell on Home (phone) and in the side menu, the desktop panel, the device switch and the **Push** row on Notification settings, the Home card in the installed app, the iPhone line on the install card, the service worker's icon, badge and tap. Changes from the plan: the friend-active check is its own daily job after the referral sync (importing the events into `referrals.py` would be circular); `createdAt` carries the site's time zone (a browser in UTC showed "1h ago" for a row 3 hours old); amounts use a no-break space so "R 1 250.00" never splits on a phone; the list wraps a long title instead of cutting it. Tests: `test_customer_notifications` (7), `test_push` (8), `test_notification_events` (8), `test_visit_changes` (19), `test_api_guard` (13), all pass; Vitest `notificationList.test.ts`, `push.test.ts`, `navigation.test.ts`; Playwright `notification-list.spec.ts` (4 pass). Not checkable on dev: a real push to a phone (`http://evergro.local` is not a secure context, so the browser cannot subscribe; the switch says why). Check it on production https with an installed iPhone (iOS 16.4 or later) and Android. Decisions #167 to #174.
- 2026-12-03, Phase 4: guide `docs/guides/see-your-notifications.md`; `choose-your-notifications.md`, `add-evergro-to-your-phone.md`, `add-a-service-visit.md`, `where-to-find-it.md`, `index.md`, the API reference and the doctypes reference updated; screenshots `notification-list-phone-light.webp`, `notification-panel-laptop-light.webp`, and `notifications-phone-light.webp` retaken (Playwright `docs-screenshots-notification-list.spec.ts`). Fix from the screenshot review: the unread dot sat alone on a line under a wrapped title; it now sits at the row's right edge. Screens checked at 414, 1280 and 1440 px in Chromium (WebKit cannot start on this server): the list, the panel, Notification settings, the Push switches, Home with the install-mode card. For the owner's iPhone: Home in the installed app (the **Know when the crew is coming** card), **Turn on notifications**, then a push for a demo visit tomorrow on production.

