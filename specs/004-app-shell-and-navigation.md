# App shell and navigation

Date: 2026-11-23
Status: **Draft.** The mockup has four tabs. This replaces the earlier three-tab plan. Changed 2026-11-28: one account menu, and the work that specs 002 and 003 already did is marked.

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
| 7 | Identity and switching | The person and the customer they act for are shown once, in one account menu (`AccountMenu.vue`). On desktop it is the bottom of the side nav: avatar, the person's name and the customer under it. On phones it is the avatar button on Home. It opens a menu with the person's customers (a tick on the active one, one tap to switch, shown only when there is more than one), **Account** and **Log out**. The page header and the Home greeting no longer show the name. The Account screen lists the customers as one-tap rows. Chosen by the owner on 2026-11-28 |
| 8 | Customer line | On phones Home shows the customer under "Hi <first name>", because there is no side nav. On desktop it is not repeated on Home. The switching loading screen (spec 003) stays |
| 9 | Back | Back goes to the previous screen when there is one, else to the parent path (`/portal/account/payments/card` to `/portal/account/payments`), so a screen opened directly still has a way back |
| 10 | Server routes | Route rules exist for `/portal/*`, `/start/*` and the bare `/promo` (spec 002). `/promo/<campaign>` is not added until spec 013 replaces the `frappe_paystack` page `/promo/summer-special` |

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

- [ ] Phase 0 (2026-11-28). Findings:
  - The router declares 27 static routes (the `/portal` tree, `/promo` and `/start/*`) and the catch-all. The server answers 200 for all of them as a customer, and as a guest the `/portal` tree answers 301 to `/login?redirect-to=<path>` and `/promo` and `/start/*` answer 200.
  - `/promo/<campaign>` answers 404 (decision 10). A path outside the three prefixes answers 404 from Frappe. An unknown path under `/portal` answers 200, and the catch-all in the router sends it to `/portal` without saying so.
  - Phase 1 is already done by spec 002. Phase 2 and Phase 3 are done by specs 002 and 003 (`PageHeader`, `HomeView` and `AccountView` share one `useProfile()` resource, and `logout()` calls the server). They only need their Playwright checks here.

- [ ] Phase 0
- [ ] Phase 1
- [ ] Phase 2
- [ ] Phase 3
- [ ] Phase 4
- [ ] Phase 5
