# Installable portal and push notifications

Date: 2026-12-02
Status: **Draft.**

## Problem

Customers reach the portal through a link in an email, and nothing reminds them that the crew comes tomorrow except, later, WhatsApp. The owner decided the portal becomes an installable web app (PWA) with push notifications now, and App Store and Play Store versions later (roadmap, owner decisions 2026-12-01).

## Goal

A customer adds Evergro to their phone's home screen, it opens full screen with the Evergro icon, and, if they allow it, they get a push notification the day before a visit and when a visit is done, as their notification settings say.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Install | A web app manifest (name Evergro, short name Evergro, start URL `/portal`, scope `/portal`, display standalone, brand colours from the shared tokens, the real icon in 192, 512 and maskable sizes) and a small service worker that caches the app shell only. No offline data: a customer must see current visits and invoices |
| 2 | Asking to install | Never on first open. A dismissible **Add Evergro to your home screen** item in the Home guide (spec 025 Phase 5) on Android (the browser's install prompt) and on iPhone (the Share, Add to Home Screen steps, because Safari has no prompt) |
| 3 | Push | Frappe v15's standard push (`frappe.push_notification`, **Push Notification Settings**), which relays through Frappe's push relay. Phase 0 checks that it works for Website Users and what the relay needs (an API key and secret from Frappe Cloud). If it does not fit, the fallback is the Web Push standard with VAPID keys kept in the site config, never in the repo |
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
