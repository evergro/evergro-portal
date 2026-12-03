# Installable portal and push notifications

Date: 2026-12-02
Status: **Phase 1 built. Phase 2 replaced by spec 044** (2026-12-03): our own Web Push with VAPID keys instead of Frappe's relay.

## Problem

Customers reach the portal through a link in an email, and nothing reminds them that the crew comes tomorrow except, later, WhatsApp. The owner decided the portal becomes an installable web app (PWA) with push notifications now, and App Store and Play Store versions later (roadmap, owner decisions 2026-12-01).

## Goal

A customer adds Evergro to their phone's home screen, it opens full screen with the Evergro icon, and, if they allow it, they get a push notification the day before a visit and when a visit is done, as their notification settings say.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Install | A web app manifest (name Evergro, short name Evergro, start URL `/portal`, scope `/portal`, display standalone, brand colours from the shared tokens, the real icon in 192, 512 and maskable sizes) and a small service worker that caches the app shell only. No offline data: a customer must see current visits and invoices |
| 2 | Asking to install | Never on first open. A dismissible **Add Evergro to your home screen** item in the Home guide (spec 025 Phase 5) on Android (the browser's install prompt) and on iPhone (the Share, Add to Home Screen steps, because Safari has no prompt) |
| 3 | Push | **Changed 2026-12-03 (owner): our own Web Push with VAPID keys, built in [spec 044](044-notifications-and-push.md); Frappe's relay is the later fallback.** Was: Frappe v15's standard push (`frappe.push_notification`, **Push Notification Settings**), which relays through Frappe's push relay. Phase 0 checks that it works for Website Users and what the relay needs (an API key and secret from Frappe Cloud). If it does not fit, the fallback is the Web Push standard with VAPID keys kept in the site config, never in the repo |
| 4 | Which pushes | Visit tomorrow, and visit done (with "See the photos"), sent where the email and WhatsApp messages are sent today, and only when the customer's notification settings allow **Visit reminders** or **Visit completed** (spec 011). Push becomes a third channel in **Notification settings**, off until the customer allows it on this device |
| 5 | iPhone | Web push works on iPhone only for an installed web app (iOS 16.4 and later). The owner's phone is an iPhone XR on Safari (memory): the walk-through (spec 040) checks it there |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Push Notification Settings` | Standard (Frappe v15) | The relay keys | None |
| `Customer Notification Setting` | Ours (spec 011) | Push as a third channel | New Select option `Push` for `channel`: one row per customer and channel already, so a channel is a row, not a field |
| `Service Visit` | Ours | Its reminder and completion trigger the push | None |

## Data

Manifest and service worker in `frontend/public/`, icons from the brand set. Option `Push` on `Customer Notification Setting.channel`. No new doctype.

## Phases

### Phase 0: facts

- On `evergro.local`: Push Notification Settings exists on v15.128 and what it needs; whether a Website User can subscribe; whether the site serves `/portal` with the right headers for a service worker scope; WebKit at 414 px install behaviour (Playwright WebKit does not install on this server: check on the owner's iPhone in spec 040).

### Phase 1: installable

- Build: Decision 1 and 2.
- Check automatically: Lighthouse PWA checks pass in CI for `/portal`; Vitest for the guide item rules (Android, iPhone, already installed).
- Check by hand: install on an Android phone and an iPhone; screenshots `install-iphone-light.webp`, `install-android-light.webp`; guide `docs/guides/add-evergro-to-your-phone.md`.

### Phase 2: push for visits

- Build: Decision 3 and 4.
- Check automatically: backend: a reminder sends a push only when the setting allows it and a subscription exists; never for another customer; Playwright: allowing push on the Notifications screen saves the setting.
- Check by hand: a demo visit tomorrow sends a push to an installed phone.

## Tests

`portal/tests/test_push.py`; Vitest for the install item; Playwright `notifications.spec.ts` (push channel).

## Out of scope

- App Store and Play Store apps, offline use, push for invoices and payments (a later choice).

## Open questions

1. Frappe's push relay needs Frappe Cloud credentials (owner). The fallback (VAPID keys) needs no account.

## Progress

- 2026-12-02: Spec written from the owner's decision of 2026-12-01 (roadmap: PWA with push notifications now).
- 2026-12-02, Phase 0 (facts, `evergro.local`, Frappe v15): **Push Notification Settings** exists (`enable_push_notification_relay`, `api_key`, `api_secret`). `frappe.push_notification.PushNotification(project)` sends through Frappe's central relay (`push_relay_server_url` in site config) to Firebase tokens that the browser gets from the relay's Firebase config; the relay registers the site through a webhook on its public URL, so dev (`http://evergro.local`, not public, not https) cannot use it. Any logged-in user may call `frappe.push_notification.subscribe`, so a Website User can. A service worker only controls pages under its own folder, and the built assets live under `/assets/portal/portal/`, so the worker is served from the site root (`/portal-sw.js`, Frappe's `page_renderer` hook) with scope `/portal`. `http://evergro.local` is not a secure context, so the worker does not register there (it does on `https` production); Chromium's installability check on `/portal` reports no errors. WebKit does not start on this server: install on the owner's iPhone in spec 040.
- 2026-12-02, Phase 1 built: `frontend/public/manifest.webmanifest` (name and short name Evergro, start URL and scope `/portal`, standalone, brand green), icons 192, 512, maskable 512 and the Apple touch icon made from `logo-icon.svg`, `frontend/public/portal-sw.js` (caches only `/assets/portal/portal/`; pages and API always from the network), `portal/website/service_worker.py`, the head tags in `www/portal/index.html`, and the **Add Evergro to your home screen** card on Home (`features/install`). Changes from the plan: the card sits on Home under the welcome checklist and shows only once the checklist is done or closed, not as a checklist item (the checklist is ticked by the server from real data, which cannot know a phone installed the app); dismissing it is kept on that phone (localStorage); Lighthouse in CI is not set up (no CI here), Chromium's `Page.getInstallabilityErrors` was used instead (empty). Tests: Vitest `install.test.ts` (4), `test_push.TestServiceWorker`. Screens: Home at 414 px with an iPhone and an Android user agent, and at 1280 px (no card). Screenshots `install-iphone-light.webp`, `install-android-light.webp`; guide `add-evergro-to-your-phone.md`. Decisions #117 to #119.
- 2026-12-02, Phase 2 **Blocked: Frappe's push relay needs the owner to enable Push Notification Settings on a public https site (Frappe Cloud registers it), and the browser subscription needs the relay's Firebase config.** Built behind the setting: the `Push` channel option (off for every kind until the customer allows it), `portal/services/push.py` (`send_to_customer`, a daily `send_reminders` for tomorrow's Upcoming visits, `send_completed` on a visit's change to Completed), sending only to the customer's own Portal Users and only while `enable_push_notification_relay` is on, and the service worker's `push` and `notificationclick` handlers. Tests: `test_push` (4 with the relay mocked). Not built: the **Push** switch on the Notifications screen and the browser's subscription (`frappe.push_notification.subscribe` with a Firebase token). To unblock on production: 1. Desk > **Push Notification Settings**, tick **Enable Push Notification Relay** and save (the site registers with Frappe's relay and fills the API key and secret; the site must be reachable on https). 2. Tell the next agent; it adds the Push channel screen and the subscription with Frappe's `frappe-push-notification` client, then checks a push on the owner's installed iPhone (iOS 16.4 or later). Fallback if the relay is refused: Web Push with VAPID keys in site config (needs the `pywebpush` package, decisions #120).
- 2026-12-03: Phase 2 moved to [spec 044](044-notifications-and-push.md) on the owner's answer (own Web Push, VAPID keys stored on Evergro Portal Settings, never logged). The relay code in `portal/services/push.py` is replaced there; the Push channel option stays.
