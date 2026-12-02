# App shell and navigation

Date: 2026-11-23
Status: **Done on evergro.local.** The mockup has four tabs. This replaces the earlier three-tab plan. Changed 2026-11-28: one account menu, and the work that specs 002 and 003 already did is marked.

## Problem

The shell and routes exist, but the header loads the customer on its own, logout does nothing on the server, deep links need the server to know every route prefix, and unknown paths silently go to Home.

## Goal

Four tabs (Home, Schedule, Support, Account) in a bottom bar on phones and a side nav on laptops. Every screen has a real URL that survives a refresh. Logout ends the server session.

## What the mockup already has

- Routes: `/portal`, `/portal/schedule`, `/portal/schedule/:id`, `/portal/support`, `/portal/account` and its sub-screens (`profile`, `password`, `properties`, `properties/:id`, `payments`, `payments/transactions`, `payments/card`, `payments/checkout`, `refer`, `notifications`, `notifications/:channel`), plus `/promo` and `/start/*`.
- `AppShell` with `SideNav`, `BottomNav`, and `PageHeader` that hides the tab bar on deeper screens.
- Tabs come from `config/navigation.ts`.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Tabs | Home, Schedule, Support, Account. The mockup wins over the older three-tab plan |
| 2 | Profile data | The header, side nav and Account screen share `useProfile()`. One request |
| 3 | Logout | `call("logout")` then go to `/`. Clear `sessionStorage` too |
| 4 | Unknown paths | A real Not found screen with a link to Home. The catch-all that redirects to `/portal` goes |
| 5 | Server routes | One route rule per prefix (`/portal`, `/promo`, `/start`) all served by the page `portal` (spec 002) |
| 6 | Page states | Every screen uses `AsyncState` for loading, error and empty |
| 7 | Identity and switching | The person and the customer they act for are shown once, in one account menu (`AccountMenu.vue`). On desktop it is the bottom of the side nav: avatar, the person's name and the customer under it. On phones it is the avatar button on Home. The menu's first row is the current customer (its name, with "Current customer" under it). When the person has more than one customer, that row has an arrow, and hovering it (tapping on a phone) opens a second menu beside it to pick another customer, with a tick on the current one. No dialog. Then **Account** and **Log out**. The page header and the Home greeting do not show the name. On phones the Account screen has no customer line under "Evergro customer since". It has a dropdown row instead, showing the current customer, which opens the list to change it (one customer: the same row without the arrow). Chosen by the owner on 2026-11-28, changed the same day from a popup |
| 8 | Customer line | On phones Home shows the customer under "Hi <first name>", because there is no side nav. On desktop it is not repeated on Home. The switching loading screen (spec 003) stays |
| 9 | Back | Back goes to the previous screen when there is one, else to the parent path (`/portal/account/payments/card` to `/portal/account/payments`), so a screen opened directly still has a way back |
| 10 | Server routes | Route rules exist for `/portal/*`, `/start/*` and the bare `/promo` (spec 002). `/promo/<campaign>` is not added until spec 013 replaces the `frappe_paystack` page `/promo/summer-special` |
| 11 | No sideways scrolling | No screen scrolls sideways, at any phone width (checked at 320 px and 390 px). The page wrapper of every screen is exactly as wide as the screen (`w-full`), because a centred wrapper in a column flex container otherwise takes the width of its widest unwrapped content, the browser zooms out and the tab bar no longer looks fixed. `overflow-x: clip` on the page is a safety net |

## Phases

### Phase 0: facts

- List the routes the router declares and the routes the server serves. Open each route directly on `evergro.local:8000` as a customer and a guest. Record which 404.
- Record how `PageHeader` and `AccountView` fetch the customer today.

### Phase 1: server serves every prefix

- Add route rules for `/portal/<path:app_path>`, `/promo/<path:app_path>` and `/start/<path:app_path>`, and the bare `/portal` and `/promo`.
- Playwright: every route in the router opens directly and refreshes without a 404, as a guest for promo routes and as a customer for portal routes.

### Phase 2: shared profile and header

- `PageHeader`, `SideNav` and `AccountView` read `useProfile()`.
- Playwright: opening `/portal` makes one `get_profile` request (count network calls).

### Phase 3: real logout

- Replace `sessionStorage.clear()` plus navigate with `logout()` from spec 002.
- Playwright: log out, press back, `/portal` asks for login.

### Phase 4: Not found and deep screens

- Add a Not found screen. Check that deeper screens hide the tab bar and show the back button, and that Back on a directly opened page goes to its parent.
- Playwright at 390 px and 1280 px wide: tabs visible on the right layout only, `/portal/account/payments` back goes to `/portal/account`, an unknown path shows Not found.

### Phase 5: active tab from the route

- The active tab is computed from the route, not local state, so `/portal/schedule/<id>` keeps Schedule active.
- Vitest: path to active tab for every route in the router.

## Tests

- Vitest: active tab for every route.
- Playwright: `e2e/shell.spec.ts` at two viewport widths.

## Out of scope

- New screens, animations, PWA and push notifications.

## Open questions

None.

## Progress

- [x] Phase 0 (2026-11-28). Findings:
  - The router declares 27 static routes (the `/portal` tree, `/promo` and `/start/*`) and the catch-all. The server answers 200 for all of them as a customer. As a guest the `/portal` tree answers 301 to `/login?redirect-to=<path>`, and `/promo` and `/start/*` answer 200.
  - `/promo/<campaign>` answers 404 (decision 10). A path outside the three prefixes answers 404 from Frappe. An unknown path under `/portal` answered 200 and the catch-all sent it to `/portal` without saying so.
  - `PageHeader`, `HomeView` and `AccountView` already shared one `useProfile()` resource (spec 002).
- [x] Phase 1 (2026-11-28). Already done by spec 002 (rules for `/portal/*`, `/start/*`, bare `/promo`; see decision 10). Playwright `e2e/shell.spec.ts` opens every route the router declares (read from `src/router/index.ts` so the list cannot drift) as a customer for the portal tree and as a guest for `/promo` and `/start/*`, and refreshes each one.
- [x] Phase 2 (2026-11-28). The identity moved into `AccountMenu.vue` (decision 7), so the header, the side nav and Account no longer each draw the name. Differences from the plan:
  - The page header lost the name and the switch. The side nav's Log out button is now an item in the menu, which owns the confirm dialog (`AppShell` no longer has one). Home shows the customer under the greeting on phones only. Account shows a plain customer line and, for more than one customer, a "Your customers" card of one-tap rows (`CustomerList.vue`). `CustomerSwitcher.vue` is deleted, and `CustomerLine.vue` and `CustomerList.vue` replace it.
  - Playwright: opening `/portal` makes one `get_profile` request (after the page the login lands on has finished loading), and on a laptop the person and the customer are each visible once on Home.
- [x] Phase 3 (2026-11-28). `logout()` already called the server (spec 002). Playwright: log out from the menu, press back, then `/portal` asks for login.
- [x] Phase 4 (2026-11-28). `NotFoundView.vue` replaces the catch-all redirect, with a **Go to Home** link. Back on a screen opened directly goes up one level (`getParentPath`), else it goes back in history. Playwright at 390 px and 1280 px: the tab bar only on phones, the side nav only on laptops, no tab bar on a deeper screen, `/portal/account/payments` Back goes to `/portal/account`, and an unknown path shows Not found.
- [x] Phase 5 (2026-11-28). `getActiveTab(path)` in `config/navigation.ts` replaces `router-link` active classes in `SideNav` and `BottomTabBar` (with `aria-current="page"`). Vitest (`navigation.test.ts`): the active tab for every route the router declares, none for the promo routes, and the parent path rules. Playwright: `/portal/schedule/v1` keeps Schedule active.
- Test results: 29 Vitest and 31 Playwright pass (with a staff login, a one-customer login and a two-customer login).
- Hand check at 390 px and 1280 px with a person who has two customers and a photo: desktop Home shows the name and customer once in the side nav and a plain "Hi Pat"; the menu lists the customers with a tick, Account and Log out; the phone shows the avatar menu, the customer line under the greeting, and the Account customer rows.
- 2026-11-28 (after review): the menu shows the current customer and opens a **Switch customer** popup, and the "Your customers" card on Account is phones only (decision 7). Screenshots of the real screens go in the docs, in light only, because the portal has no dark mode (see `DOCS.md`).
- 2026-11-28 (after review, built):
  - The account menu shows the current customer ("Current customer" under its name) and, for more than one customer, **Switch customer**, which opens a popup (`SwitchCustomerDialog.vue`) of one-tap rows (`CustomerRows.vue`, also used by the Account card). The "Your customers" card on Account is phones only (`md:hidden`). Playwright: the menu, the popup, closing it, the card at 390 px, and no card at 1280 px.
  - **Bug found and fixed:** a login with no customer looped between `/portal` and `/login` (19 page loads in 6 seconds), because every 403 went to login and `/login` sent a logged in person straight back. The server now raises `NotLinkedToCustomer` (a `PermissionError` subclass, so `exc_type` tells it apart), and `handleRequestError` in `config/session.ts` shows `NotLinkedScreen.vue` ("Your login is not linked to a customer account yet", with Log out) instead of redirecting. Tests: 2 backend (own error for no customer, plain error for a guest), 4 Vitest, 1 Playwright (a clear message, fewer than 5 page loads, logout works).
  - Docs: guides for logging in and out, finding your way around, switching customer and linking a login to a customer (staff), with light screenshots at 390 px and 1280 px under `docs/images/guides/`. Taken from `e2e/docs-screenshots.spec.ts` with demo data, converted by `scripts/to_webp.py`. No dark versions, because the portal has no dark mode (`DOCS.md`).
  - Checked in Desk: on the Customer form **Portal Users** is its own tab, not part of **Settings**.
- 2026-11-28 (second review): the menu's current customer row opens a hover submenu instead of a popup, and phones get a dropdown row on Account (decision 7). The Schedule screen was 476 px wide on a 390 px phone, which made the page zoom out and scroll sideways and the tab bar look unfixed (decision 11).
- 2026-11-28 (second review, built):
  - Laptop: the menu's first row is the current customer ("Current customer" under its name) with an arrow when there are several, and pointing at it opens a second menu of the customers (the active one says "Current"). No dialog: `SwitchCustomerDialog.vue`, `CustomerRows.vue` and `CustomerList.vue` are deleted. The row is a `frappe-ui` Dropdown submenu option.
  - Phone: the customer line under "Evergro customer since" is gone from Account. `CustomerSelect.vue` is a "Current customer" box that opens the list (one customer: the same box with no arrow), phones only. The Home avatar menu has the same submenu (tap).
  - **No sideways scrolling.** Cause of the unfixed tab bar on Schedule: the page wrapper (`mx-auto max-w-4xl`) in the column flex `main` did not stretch because of its auto margins, so it took the width of its widest unwrapped content, the status legend (476 px). The browser then zoomed out (viewport 477 px on a 390 px phone), scrolled sideways, and the "fixed" bar sat at the bottom of the wider page. Only Schedule did it, at 390 px and 320 px (all 27 routes were measured). Fixes: every child of `main` is `w-full` (`*:w-full`), `overflow-x: clip` on `html` and `body` as a safety net, and the `min-width: 320px` on `body` is removed because it could force a sideways scroll on narrower screens.
  - Playwright: nothing scrolls sideways on any route at 390 px and 320 px (scroll width, a forced sideways scroll, and the wrapper width), and the tab bar stays at the bottom of Schedule, also after scrolling, in mobile emulation. With both fixes removed these fail (Schedule 476 > 390, viewport 477 against 390) and with them they pass.
  - Docs: `switch-customer.md` and `find-your-way-around.md` and their screenshots are updated (the popup image is replaced by the hover menu and a phone dropdown image).
- 2026-12-01 (owner review 2): **The page jumped when a menu or dialog opened.** Brought back by `6db90fe`, which added `scrollbar-gutter: stable` on `html` (desktop) to stop the fixed bars moving. reka-ui's scroll lock (used by every frappe-ui Dropdown, DatePicker and Dialog) still added `padding-right` equal to the scrollbar width to `body`, so the page was compensated twice and the content shrank 15 px. No dependency changed (frappe-ui 1.2.0, reka-ui 2.10.5 throughout); `0fd7303` did not touch it. Fix in one place: `App.vue` wraps the app in reka-ui's `ConfigProvider` with `scroll-body` off, so the gutter is the only compensation; `reka-ui` is now a direct dependency at the version frappe-ui already uses. Phones use overlay scrollbars, so the gutter stays desktop-only. Playwright `dialog-no-shift.spec.ts` (headless scrollbars kept on) measures the content and the fixed bar before and after the account menu and the Log out dialog at 1280 (classic scrollbar) and 414 (touch phone); it fails on the old code (1009 to 994 px) and passes now.
