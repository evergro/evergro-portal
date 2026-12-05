# Notifications page and events, the branded member offer, and the full-screen mobile offer

Date: 2026-12-05
Status: **Done** (Phases A to D and the docs, 2026-12-05).

## Problem

The bell's list (spec 044) tells a customer about eight events only, opens a side panel on a desktop and has no action under a row, so a customer who reads "Payment failed" still has to find the checkout. The member offer popup looks like a plain dialog next to the branded mockup, and its Yes changes the plan without saying what is due or where to pay; on a phone the offer landing page is a small hero above text instead of the mockup's full-screen story.

## Goal

A customer opens **Notifications** on a phone or a laptop, filters by Visits, Billing, Offers, Referrals or Account, sees what happened with the key facts, and taps the action under a row (Pay now, Update card, View visit, Review quote) to land on the existing screen that settles it. While the portal is open on a desktop, a new notification shows as a toast at the top right. Every event a customer needs to know about writes one row and, where their settings allow, one push with the same words. A member offer looks like the brand; Yes takes the customer through the screens they already know (the day picker, the checkout). On a phone, an offer link opens as a full-screen story, and the questions read like the next pages of it.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Page, not panel | `/portal/notifications` is the one list on both widths (owner, item 2: "prefer the page, keep bell count"). The desktop side panel (spec 044 Decision 12) is removed; the side menu's bell links to the page and keeps the unread count. The app header is not changed: the page keeps the header every deeper screen has (Back and the title) |
| 2 | Layout | Per the owner's mockups (`specs/assets/notification-desktop-with-new-notification.png`, `notification-mobile-with-new-notification.png`): a top line "N unread" (or "You're all caught up", with Mark all read hidden), **Mark all read** and an edit pen that opens Notification settings; chips All, Visits, Billing, Offers, Referrals, Account (a sideways scroll on a phone); groups **Today** and **Earlier** (spec 044's This week is dropped, as in the mockup); one card per group; each row has the kind's coloured icon, a bold title, the body (two lines at most) with the key facts, the relative time, an unread dot, a soft yellow tint while unread, and an action link under the body. On a desktop the list is a centred column (max 42rem) |
| 3 | Filter | The chip is in the address (`?kind=billing`), so a refresh keeps it. The chip a kind belongs to and its action label live in one table in `notificationList.ts` |
| 4 | Action | The row's link is the log's standard `link` field, written by the event. Tapping the row or its action does the same: mark it read, open the link. Quote sent → the quote link page; Payment failed → the checkout for that invoice ("Update card": paying with a new card saves it); Invoice issued and overdue → the checkout ("Pay now"); visit events → the visit detail; offers → Home with the popup; referrals → Refer a friend; account events → the property, Payments or the card screen |
| 5 | Toast | Frappe already publishes the realtime `notification` event to the login's room when a Notification Log is inserted. The portal connects to Frappe's socket.io (the `socket.io-client` that frappe-ui already brings, made a direct dependency), and on the event reloads the list. A row that was not in the list before shows as a toast at the top right on a desktop (icon, title, body, "Just now", action, close; gone after 8 seconds or on close). A phone only updates the count: a toast over a phone screen hides what the customer is doing, and the phone has the push |
| 6 | Push | Same title and body as the row (spec 044 already sends the log's own subject and content) |
| 7 | New kinds | One `Notification Type` record each: **Quote Sent**, **Card Saved**, **Payment Failed**, **Invoice Overdue**, **Service Paused**, **Visit Scheduled**, **Visit Skipped**, **Visit Change Requested**, **Visit Day Changed**, **Plan Started**, **Plan Changed**, **Billing Day Changed**, **Card Expiring**, **Referral Reward**. Push setting per kind: visits → Visit reminders, money and account → Payment receipts and reminders, referral reward → Referral updates |
| 8 | Once | One row per login, kind and record, as spec 044 Decision 3. The record: Quotation, card (Paystack Customer Authorization), Paystack Payment Log, Dunning, the pause's Tag Link, the first new Service Visit, the Service Visit, the Address, the Subscription, the Sales Invoice. Three customer actions can repeat on one record and are fired once per action, not per save: a new move request after a decline, a plan change and a billing day change |
| 9 | frappe_paystack events | Hooked from the portal's `hooks.py` on that app's own doctypes, without a change to its repo: `Paystack Payment Log` on_update turning **Failed** for a Sales Invoice (Payment failed), `Dunning` on_submit (overdue reminders; the third carries the late fee), `Tag Link` after_insert of the **Service Paused** tag on a Customer (paused), `Paystack Customer Authorization` after_insert (Card saved: the R1 card check or any saved card) |
| 10 | Visits scheduled | One row per subscription and batch of new visits, not one per visit, listing their dates ("Tue 2, 9, 16 and 23 Dec"). Written where the visits are made (`visit_schedule.create_visits_for_subscription` and the first visits at sign-up) |
| 11 | Card expiring | Daily: an active card whose expiry month is next month, once per card |
| 12 | Referral reward | A submitted invoice of a referrer that carries the referral discount: "Your referral discount took R… off INV-…" |
| 13 | Member offer look | `MemberOfferDialog` takes the mockup popup's design (`MemberPromoPopup.vue`: dark green card, yellow wave, gift tile, big uppercase headline, yellow button, Maybe later). The unused mock popup, `getMemberPromos`, its mock data and the `MemberPromo` type are deleted |
| 14 | Member offer Yes | Deals that change the monthly plan count from the next invoice (spec 033), so nothing is due now: the popup says what changes on the next invoice and offers **See my plan** (the property screen). A member offer may now also hold a once-off add-on (the clean-up) as **Percent off first month** with an Item: Yes asks the day with the existing date picker (the property's zone open days, holidays out), makes the Sales Order and its Sales Invoice now at the deal price, and opens the existing checkout for that invoice, which offers the saved card. A free once-off add-on still asks the day and has nothing to pay. No new charge path |
| 15 | Mobile offer landing | Below `md`, `/offer/<slug>` is the mockup's full-screen story (`specs/assets/promo-full-screen.png`): the hero photo full-bleed under a dark green gradient, story progress segments at the top, **Skip** (to the address step), the campaign pill, the big headline, the reward, the short text, the Google rating line, the yellow button, a Terms link and the footer line "Free first cut · 4 weeks' notice" (never "cancel any time"). The desktop layout is unchanged. No page scroll. Without a hero image, the mowing stripes stand in |
| 16 | Story questions | Below `md`, each question step shows its picture full-bleed behind a dark gradient, the question and the answers at the bottom, the journey bar on top. Measure, plan and details stay as they are |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Notification Log` | Standard | Every row and push | None |
| `Notification Type` | Standard | The kind of each row | Fourteen new records (fixture), Decision 7 |
| `Customer Notification Setting` | Ours (spec 011) | The Push gate per kind | None |
| `Web Push Subscription` | Ours (spec 044) | The push | None |
| `Campaign`, `Campaign Deal` | Standard and ours | The member offer and its deals | None. A member offer's deal rule (spec 033) now also allows **Percent off first month** with a once-off add-on Item |
| `Quotation`, `Sales Invoice`, `Sales Order`, `Subscription`, `Service Visit`, `Address`, `Customer`, `Customer Referral` | Standard and ours | Event sources | None |
| `Paystack Payment Log`, `Paystack Customer Authorization` | frappe_paystack | Payment failed, card saved, card expiring | None; hooked from the portal |
| `Dunning`, `Tag Link` | Standard | Overdue reminders, service paused | None |

No new doctype or field.

## Data

- Fixture `Notification Type`: the fourteen records of Decision 7, added to `CUSTOMER_NOTIFICATION_TYPES` (so `notification_skip_email_types` covers them).
- Python dependency: none new. Frontend dependency: `socket.io-client` (already installed through frappe-ui) listed directly.
- Boot: the portal page passes `sitename` and, on the development server only, `socketio_port`, as Frappe's own Desk does.

Messages (title, then body):

| Event | Title | Body | Opens |
| :--- | :--- | :--- | :--- |
| Quote sent | Quote sent | Your custom quote Q-0012 is ready. Accept it to start your plan. | `/quote/<name>?key=<key>` |
| Card saved | Card saved | Your Visa ending 4081 is saved for your monthly invoices. | `/portal/account/payments/card` |
| Payment failed | Payment failed | Your card was declined for INV-1048 (R650,00). Update your card to avoid a late fee. | checkout for the invoice |
| Overdue 1, 2 | Invoice overdue | INV-1048 for R650,00 was due 3 December. Please pay it now. | checkout |
| Overdue 3 | Late fee added | INV-1048 is overdue, so a late fee of R65,00 applies. Pay now to keep your visits going. | checkout |
| Service paused | Visits paused | An invoice is overdue, so your visits are paused. They start again once it is paid. | `/portal/account/payments` |
| Visits scheduled | Visits booked | Your visits for December: Tue 2, 9, 16 and 23. | the first visit |
| Visit skipped | Visit skipped | We won't come on Tuesday 8 December. Your price does not change. | the visit |
| Move requested | Request received | You asked to move Tuesday 8 December to Thursday 10 December. We'll confirm soon. | the visit |
| Visit day changed | Your visit day is changing | From 15 December the crew comes on Wednesdays at 12 Oak Street. | `/portal/schedule` |
| Plan started | Your plan has started | Premium, weekly, at 12 Oak Street from 2 December. | the property |
| Plan changed | Your plan changed | Your plan at 12 Oak Street is now R1 250,00 a month, from your next invoice. | the property |
| Billing day changed | Billing day changed | Your invoices now come on the 25th of each month. | `/portal/account/payments` |
| Card expiring | Your card expires soon | Your Visa ending 4081 expires at the end of January. Add your new card before then. | `/portal/account/payments/card` |
| Referral reward | Referral reward earned | Your referral discount took R120,00 off INV-1050. | `/portal/account/refer` |

## Phases

### Phase A: the page, the rows and the toast

- Build: `NotificationsView` with the header line, chips in the address, Today and Earlier cards, the row design and action link, empty and caught-up states; the side menu's bell links to the page (panel removed); invoice-issued rows open the checkout; the realtime connection and the desktop toast.
- Check automatically: Vitest for grouping, the chip filter and the toast's new-row pick; Playwright `notification-list.spec.ts` (list, chips, action marks read and opens the screen, caught up, desktop toast on a new log).
- Check by hand: a seeded customer at 1280 and 414 px.

### Phase B: the new events

- Build: the fourteen kinds and their senders in `notification_events.py` (and a second module when it grows past 500 lines), hooks and the daily card job.
- Check automatically: a backend test per event, once per record, push only where allowed.
- Check by hand: the walk-through customer's list shows each kind with its icon and action.

### Phase C: the branded member offer

- Build: `MemberOfferDialog` in the popup design; the once-off deal rule; the day step with the existing date picker; `respond_to_member_offer` returns the invoice due now; Yes opens the checkout or says what changes and **See my plan**; the mock popup and data deleted.
- Check automatically: backend tests for the once-off deal (order, invoice, amount) and the plan-only deal (nothing due); Playwright `member-offer.spec.ts` accept → checkout.
- Check by hand: Home with a running member offer at 1280 and 414 px.

### Phase D: the full-screen mobile offer

- Build: the story landing below `md`, the story question steps below `md`.
- Check automatically: Playwright `offer.spec.ts` at 414 px (full-bleed hero, Skip, CTA, terms, footer wording, no page scroll) and the questions at 414 px; the desktop tests stay green.
- Check by hand: 414 and 1280 px, light only (the offer pages are always dark green).

## Tests

- Backend: `test_customer_notifications`, `test_notification_events`, `test_notification_events_more` (Phase B), `test_member_offer_checkout` (Phase C).
- Vitest: `notificationList.test.ts`, `notificationToast.test.ts`.
- Playwright: `notification-list.spec.ts`, `member-offer.spec.ts`, `offer.spec.ts` (mobile story).

## Out of scope

- Toasts on a phone (Decision 5), a realtime list on other screens than the bell's count.
- The mockup's **How did we do?** and **Ticket resolved** (spec 044 Out of scope).
- Changing frappe_paystack.
- A one-tap charge of the saved card outside the checkout (owner, item 4).

## Open questions

None. Decisions taken without the owner are in `decisions-2026-12-02.md` (#215 onwards).

## Progress

- 2026-12-05: Spec written from the owner's asks of 2026-12-05 evening (items 1 to 5) and the four mockups.
- 2026-12-05, Phase A: the page per the mockups (unread line or "You're all caught up", Mark all read, the pen to Notification settings, chips in `?kind=`, Today and Earlier cards, soft yellow unread rows, the action under each row), the desktop side panel removed and the side menu's bell linked to the page, the realtime socket (`useNotificationRealtime`, boot `sitename` and the development `socketio_port`) and the desktop toast. Invoice issued now opens the checkout for its invoice. Changes from the plan: the relative time reads "35 min ago", "3 h ago", "Yesterday", "4 days ago" as in the mockup; the toast test writes a row with `e2e_notifications_seed.send_new_notification`. Tests: Vitest `notificationList.test.ts` (7), Playwright `notification-list.spec.ts` (6 pass, including the toast through the real socket), backend `test_notification_events`, `test_customer_notifications`, `test_boot` pass. Checked at 1280 and 414 px in Chromium.
- 2026-12-05, Phase B: the fourteen Notification Types (fixture, `CUSTOMER_NOTIFICATION_TYPES`, the push kind of each in `SETTING_KINDS`); `billing_events.py` (quote sent, card saved, payment failed, invoice overdue and the late fee, visits paused, card expiring, referral reward) and in `notification_events.py` visits booked, visit skipped, move request received, visit day changed, plan started, plan changed and billing day changed. Hooks: Quotation on_submit, Paystack Customer Authorization after_insert, Paystack Payment Log **on_change** (frappe_paystack marks a declined charge Failed with `db_set`, which runs on_change, not on_update), Dunning on_submit, Tag Link after_insert, Subscription after_insert and on_update, Sales Invoice on_submit, the daily card job; the skip, the move request, the zone change and the billing day call their event. Changes from the plan: the visit day change is one row per change of the Address (a later zone change of the same property is a new event), like the three customer actions of Decision 8; the zone change's remade visits are not announced as new visits (it sends its own row); visits booked is written where the visits are made, with `is_announced`. Tests: `test_notification_events_more` (14), and `test_visit_schedule`, `test_zone_change`, `test_visit_changes`, `test_billing_day`, `test_billing_day_api`, `test_notification_events`, `test_customer_notifications`, `test_push`, `test_quote_link`, `test_member_offers`, `test_offer_sign_up`, `test_property_plan`, `test_referrals` all pass. `e2e_notifications_seed.seed_showcase` writes one of each money kind for the screenshots.
- 2026-12-05, Phase C: `MemberOfferDialog` in the mockup popup's look (frappe-ui `Dialog` in its `bare` mode, so the iOS tap fix of decision #203 still holds), with the offer, confirm and done steps of spec 033 kept; `MemberPromoPopup.vue`, `getMemberPromos`, its mock data and the `MemberPromo` type deleted. A member offer may now hold a once-off add-on (Free add-on, or Percent off first month with an Item): the preview gives its price after the deal (to the whole rand, as the invoice rounds), the property's open days and the total due now; Yes needs a day from the same day chips as **Start this plan**, then makes the Sales Order for that day and its invoice now, and the popup opens the portal's checkout for that invoice. With nothing due the done step says what changes on the next invoice and offers **See my plan**. A free once-off bills R0, which writes no Invoice issued row. Tests: `test_member_offer_plans` (9, three new for the once-off deal), `test_api_guard`; Playwright `member-offer.spec.ts` (5, the new one accepts a half-price clean-up and lands on the checkout). Checked at 1280 and 414 px.
- 2026-12-05, Phase D: `OfferStory.vue` renders a running offer below `md` (`usePhoneScreen`, so only one layout is in the page and every test id stays unique): the hero full-bleed under a dark green gradient (the mowing stripes without a hero), four story segments, Support and **Skip** (to the address step), the campaign pill or "<name> invited you", the headline, the reward, the text, the Google rating, the yellow button, **Terms and conditions** and the footer line (the reward, "4 weeks' notice", the end date). `StepShell` takes `isStory` and the question's picture: below `md` the picture is full-bleed behind a gradient and the question and its answers sit at the bottom. Changes from the plan: the story header has no logo, as in the mockup (at 360 px the logo and Support touched), and keeps Support beside Skip; the members-only and "updating our prices" pages keep today's layout on a phone. Desktop unchanged (checked at 1280 px). Tests: Playwright `offer.spec.ts` (54 pass, two new for the phone story and the story question), `offer-flow.spec.ts`, `offer-referral.spec.ts`. Checked at 360, 414 and 1280 px in Chromium.
- 2026-12-05, Phase A redone from the owner's mockup source (`specs/assets/MVP Customer Web App/`, the owner's reference, kept untracked): the kind table in `notificationList.ts` is the mockup's event catalogue (icons, tones info, success, warning and danger, chips, action labels); the page takes its markup (Mark all read hidden, not greyed, when nothing is unread, and no "Simulate a new notification"); `NotificationToasts.vue` is its stacked toasts (at most three, 7 seconds, the whole card opens the row). The rows' titles and bodies follow the catalogue where they stay true: Visit tomorrow, Visit done, Visit moved, Move request declined, Visits booked, Visit skipped, Move request received, Visit day changed, Plan started, Plan changed, Invoice issued ("Invoice INV-… for R… is ready to pay. Due …"), Payment received ("… against INV-…"), Card saved, Payment failed, Invoice N days overdue, Late fee added, Service paused (now opens the checkout), Billing day changed, Card expiring soon, Referral added, Referral active, Reward earned. Kept from the owner's words, not the mockup: "You're all caught up", Quote sent with **Review quote** to `/quote/<name>?key=<key>` (the supervisor confirms the route), Payment failed opening the checkout of its invoice, a skipped visit says "Your price does not change" (the mockup's "will not charge for it" is not true for a monthly plan). Tests: `test_notification_events`, `test_notification_events_more`, `test_visit_changes`, `test_customer_notifications`, `test_push` pass; Vitest and `notification-list.spec.ts` rerun.
- Left (usage limit, 2026-12-05): the docs pass. `docs/guides/see-your-notifications.md` still describes the side panel and the old wording, `where-to-find-it.md` links `notification-panel-laptop-light.webp`, `see-whats-next-on-home.md` (member offer), `run-a-campaign-offer.md` and `sign-up-from-an-offer.md` (phone story) need the new screens, `data-model.md` the fourteen Notification Types, and `docs/reference/api.md` the `day` argument of `respond_to_member_offer`. The screenshot specs are ready: `docs-screenshots-notification-list.spec.ts`, `docs-screenshots-member-offer.spec.ts` and the question test in `docs-screenshots-offer-landing.spec.ts` (run with `E2E_SCREENSHOT_DIR`, then `scripts/to_webp.py`). Then mark the spec Done and move it to `specs/done/`.
- 2026-12-05: Docs pass done: the five guides, the API reference, the data model and new screenshots (list, laptop page, toast, member offer and its day step, phone story, a question). The unused side panel image is removed.
- 2026-12-05: The four story segments are removed from the phone landing page (owner: the progress shown was not accurate).
