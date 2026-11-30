# Home

Date: 2026-11-23
Status: **Done (2026-11-30).**

## Problem

Home shows a greeting, the next visit, the last visit and, for new customers, a getting-started checklist and a promo popup. All of it is fake today.

## Goal

A customer opens the app and sees, from real data: who they are, when the crew comes next (with any reschedule notice), what happened last time, and what they still need to set up.

## What the mockup does

`HomeView` calls the customer, next visit and last visit loaders. A "new member" flag in `localStorage` shows a checklist and the `MemberPromoPopup`. The next visit can be `Rescheduled` and then shows its reason.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One request | `get_home()` returns the customer's first name, `nextVisit`, `lastVisit`, `notice` and `checklist` |
| 2 | Next visit | The earliest `Service Visit` with `scheduled_date >= today` and status `Upcoming` |
| 3 | Visit notice | A `Rescheduled` visit shows from 7 days before its original date until its new visit's date has passed, however the new visit ended. A `Skipped` visit shows until 2 days after its date. When several qualify, the soonest date wins. The notice names both dates ("Your visit of 16 November moved to 14 December"), the reason, and links the new date to the new visit (decided 2026-11-28) |
| 4 | Last visit | The latest `Service Visit` with status `Completed`, with the before and after photos |
| 5 | Checklist | Server truth, not `localStorage`: account created (always done), contact method chosen (any `Customer Notification Setting` saved), access notes added (any property has `custom_access_notes`), card added (an active card exists). Items 2 and 3 read data that specs 011 and 008 create, so Phase 4 is built after them (decided 2026-11-28) |
| 6 | Checklist dismiss | Stays in `localStorage` for now (per device) |
| 7 | New member | The customer was created in the last 14 days and the checklist is not complete |
| 8 | Promo popup | Not changed by this spec. `MemberPromoPopup` and `PromoBanner` stay on the mocks until spec 013, which is built last (decided 2026-11-28) |
| 9 | No browser cache | `useHome` has no `cache` option. The browser cache is not keyed by customer, and a login can switch customers (as in spec 006, decided 2026-11-28) |

## Code

```python
# portal/api/portal.py
@frappe.whitelist()
def get_home() -> dict:
	return home.get_home(get_customer_for_session())
```

```ts
// frontend/src/data/useHome.ts
import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { HomeData } from "@/types";

export function useHome() {
  return createResource<HomeData>({
    url: `${config.apiPath}.get_home`,
    method: "GET",
    auto: true,
  });
}
```

`HomeData` is a new type: `{ firstName, nextVisit: Visit | null, lastVisit: Visit | null, notice: Visit | null, checklist: ChecklistItem[], isNewMember: boolean }`. Add it to `src/types/index.ts`.

## Phases

### Phase 0: facts

- Confirm Service Visit exists with data (spec 006 Phase 1). Count a test customer's upcoming, completed, skipped and rescheduled visits.
- Read `HomeView`, `VisitCard` and the checklist component and list every field they read.

### Phase 1: greeting from the session

- `get_home()` returns only `firstName` and empty everything else. `HomeView` uses `useHome()` and `AsyncState`.
- Backend test for the shape. Playwright: Home shows the test customer's first name.

### Phase 2: next and last visit

- Add `nextVisit` and `lastVisit`. Empty states for none.
- Backend tests: a customer with both, one with neither, one whose visits belong to someone else. Playwright: both cards render.

### Phase 3: reschedule notice

- Add `notice`. Tests: original date in 3 days, new date in 3 days, if it's not the next visit or original date is 10 days away (no notice), a skipped visit has notice till 2 days pass.
- Playwright: seed a rescheduled pair and see the reason and the link to the new visit.

### Phase 4: checklist and new member

- Add `checklist` and `isNewMember`. Remove the `localStorage` new-member flag. Tests: each item ticks when its data exists; a customer 20 days old is not new.
- Playwright: a new customer sees four items, saving notification settings ticks the second.

### Phase 5: photos and docs

- Before and after photos in the last-visit card, with a placeholder while loading. Light and dark screenshots in `docs/`.

## Tests

- Backend: `portal/tests/test_home.py`.
- Vitest: `useHome` with a fake fetcher.
- Playwright: `e2e/home.spec.ts`.

## Out of scope

- Payment failed alerts. They are not in the mockup. Add them with spec 009 if wanted.
- Editing anything on Home.

## Open questions

None.

## Progress

- [x] Phase 0 (2026-11-28)
- [x] Phase 1 (2026-11-28)
- [x] Phase 2 (2026-11-28)
- [x] Phase 3 (2026-11-28)
- [x] Phase 4 (2026-11-30)
- [x] Phase 5 (2026-11-29)

### Phase 0 facts

Checked on `evergro.local` on 2026-11-28.

| Thing | Found |
| :--- | :--- |
| Service Visit | Exists with data. `E2E Schedule Customer` and `Gomolemo` each have 3 Upcoming, 15 Completed, 1 Skipped and 1 Rescheduled. `E2E Other Customer` has 1 Completed |
| Rescheduled pair | `SV-2026-00161` (16 Nov, "Heavy rain was forecast.") points to `SV-2026-00165` (14 Dec) through `rescheduled_to`. The original date has passed and the new visit is still ahead, so the demo customer always has a notice under decision 3. The Phase 3 Playwright test uses it |
| Next visit today | `SV-2026-00163`, 30 Nov |
| Visit shape | `serialize_visit` in `portal/services/serializers.py` already returns the `Visit` type, including `reason`, `newDate`, `newVisitId`, `beforePhoto` and `afterPhoto`. Home reuses it |
| Customer age | `Gomolemo` created 2026-10-05 (54 days, not new). The E2E customers are recreated by the test seed, so they are always new |
| Checklist: contact method | `Customer Notification Setting` does not exist yet. Spec 011 creates it |
| Checklist: access notes | `Address.custom_access_notes` does not exist yet. Spec 008 creates it |
| Checklist: card | `Paystack Customer Authorization` exists with `customer` and `active` |

Fields `HomeView` reads today:

| Source | Fields |
| :--- | :--- |
| `useProfile()` | `firstName` (greeting) |
| next visit (mock `getNextVisit`) | `reason`, `newDate`, `date`, `timeWindow`, `service`, `property` |
| last visit (mock `getLastVisit`) | `date`, `status`, `beforePhoto`, `afterPhoto`, `summary` |
| `localStorage` `evergro-new-member` | the first name in "Welcome, …". Set by `PromoSuccessView` |
| local `checklist` array | `id`, `label`, `done`, `to` |

There is no separate `VisitCard` or checklist component on Home. Both cards and the checklist are inline in `HomeView.vue`. `features/schedule/VisitCard.vue` belongs to the Schedule list.

Differences from the plan:

- The mockup shows the reschedule notice from `nextVisit.reason`. Decision 3 moves it to its own `notice`, so Phase 3 changes that card's source.
- `MemberPromoPopup` is mounted in `AppShell.vue` on `/portal`, not in `HomeView`. It loads from the mock `getMemberPromos` and remembers dismissals in `sessionStorage`, not `localStorage`.
- Home also shows `PromoBanner` (mock `getActivePromo`) and a Refer a friend card. This spec does not name them. They stay as they are (spec 010 and 013). The promo popup is left until spec 013 too (decision 8).
- The code sample uses `cache: ["portal", "home"]`. Spec 006 dropped `cache` because the browser cache is not keyed by customer and a login can switch customers. Answer: no cache (decision 9).
- Checklist items 2 and 3 read data that specs 011 and 008 create. Answer: Phase 4 is built after those specs (decision 5).
- [ ] Phase 2
- [ ] Phase 3
- [ ] Phase 4
- [ ] Phase 5

### Phase 1 notes

- `get_home()` in `portal/api/portal.py` calls `portal/services/home.py`. It returns `firstName`, `nextVisit: null` and `lastVisit: null`. The first name is the User's, as on the profile, through `get_first_name()`, now shared with `profile.py`.
- Changed from the plan: `HomeData` has only the keys whose shape is settled (`firstName`, `nextVisit`, `lastVisit`). `notice` joins in Phase 3, and `checklist` and `isNewMember` in Phase 4, so no empty key is typed ahead of its phase.
- `HomeView` reads the greeting and both visit cards from `useHome()`. The mock `getNextVisit` and `getLastVisit` became one mock `getHome`, used only when `VITE_USE_MOCK_API` is on. On the real site the visit cards stay hidden until Phase 2 fills them.
- `useHome` makes a new resource each time Home opens, so visits are fresh, and has no `cache` (decision 9).
- Checks: `test_home.py` (4 tests, full backend suite 123 passed), `useHome.test.ts`, `e2e/home.spec.ts` with the shell, customer and foundation Playwright tests (24 passed, 5 skipped for want of `E2E_MULTI_*`), `ruff` and `vue-tsc` clean.

### Phase 2 notes

- `get_home()` now fills `nextVisit` (earliest `Upcoming` from today, then by time window) and `lastVisit` (latest `Completed`) with the same `get_visit()` the Schedule uses, so both have the `Visit` shape.
- Empty states: "Nothing booked yet" for no next visit, "No visits yet" for no last visit. They show only once Home has loaded, so nothing flashes while loading.
- The last-visit card shows the photos only when both exist, as the Schedule does. Phase 5 adds the loading placeholder.
- Checks: `test_home.py` 9 tests (with both, with neither, another customer's visits, a visit today, the `Visit` keys); `e2e/home.spec.ts` 3 tests (the cards match `get_home` for the demo customer, and the other demo customer sees "Nothing booked yet").

### Phase 3 notes

- `get_home()` returns `notice`, a `Visit` (the same shape as the other cards), so it already carries `status`, `reason`, `date`, `newDate` and `newVisitId`. No separate `HomeNotice` type was needed.
- Changed from the plan: the rules in decision 3 replaced "original or new date within 7 days" (answered 2026-11-28). Skipped visits now get a notice too.
- The notice card now reads `notice`, not `nextVisit.reason`, and says "Your visit of <date> moved to <new date>." with the new date as a link, or "Your visit of <date> was skipped."
- A bug on the way: `list()` wrapped round an unrun query object looped forever and hung the dev server until bench was restarted. Fixed before commit; the tests now cover each rule.
- Checks: `test_home.py` 19 tests (original in 3 days, 10 days away, new date still ahead after the original, new visit completed, new date passed with the new visit skipped, new visit today, skipped 2 and 3 days ago, the soonest of several, another customer's); `e2e/home.spec.ts` 5 tests, with the shell, customer and schedule tests: 39 passed, 5 skipped for want of `E2E_MULTI_*`.

### Phase 5 notes

- `BeforeAfter` pulses each photo until it loads and fades it in. A photo that fails stops pulsing and leaves the grey box. The component is shared, so Schedule gets the same placeholder.
- Changed from the plan: screenshots are light only. The portal has no dark mode yet, and `DOCS.md` says to take light only until it has.
- Changed from the plan: the phone screenshots are two screens (`home-visits-phone`, `home-last-visit-phone`), not one full page, because the fixed tab bar lands in the middle of a full-page shot.
- New `e2e/docs-screenshots-home.spec.ts` takes them with the demo customers. New guide `docs/guides/see-whats-next-on-home.md`, a `get_home` entry in `docs/reference/api.md`, and links from `docs/index.md` and `find-your-way-around.md`.
- Not done: `home-phone-light.webp` and `home-laptop-light.webp` in `find-your-way-around.md` still show the old sample visit cards. `docs-screenshots.spec.ts` retakes them, but it needs the `E2E_MULTI_*` login, which is not set on this machine.
- Checks: `BeforeAfter.test.ts` (3 tests); `e2e/home.spec.ts` checks that both photos on the last-visit card finish loading. Full runs: backend 138 passed, Vitest 50 passed, Playwright 54 passed and 17 skipped (screenshot specs and `E2E_MULTI_*`), `ruff` and `vue-tsc` clean.

### Fix: greeting follows the time of day

- The line above "Hi <name>" was always "Good morning". It now comes from `getGreeting()` in `frontend/src/features/home/greeting.ts`, using the browser's clock. It picks one line at random, once per visit to Home, from lines that fit the hour: morning 06:00 to 11:59, afternoon 12:00 to 16:59, evening 17:00 to 21:59, late night 22:00 to 03:59, early bird 04:00 to 05:59. It also uses lines for the day ("Happy Saturday", "Enjoy the weekend", "The weekend is nearly here" on Friday afternoon, "Hope your week is off to a good start" on Monday morning), but only from 06:00 to 21:59. "Welcome back" and two similar lines can show at any time.
- The browser's clock is used, not the server's, because the greeting is about the customer's own time of day.
- Checks: `greeting.test.ts` (5 tests) checks every hour of five days and fails when a wrong-time line is added (checked by putting "Good morning" in the evening lines). Vitest 79 passed, `vue-tsc` clean. On `evergro.local` on a Sunday at 06:36, Home showed "Enjoy the weekend" and "Rise and shine".

### Phase 4 notes

- `get_home()` returns `checklist` (`HomeChecklist`: `account`, `contact`, `accessNotes`, `card`, all booleans) and `isNewMember`. The labels and links stay in `HomeView`, because they are screen text, not data.
- Changed from the plan: "contact method chosen" counts a `Customer Notification Setting` that was changed after it was made (`modified > creation`). Spec 011 makes the row on first read, so merely opening a channel must not tick the item. The Save button is disabled until a switch changes, so a saved row always differs.
- The card item checks that an active `Paystack Customer Authorization` exists. It never reads the authorization code.
- `HomeView` no longer reads the `evergro-new-member` flag, and `PromoSuccessView` no longer sets it. The welcome line uses the first name from `get_home`. Dismissing the card is a per-device `localStorage` flag (decision 6).
- New e2e seeds `make_new_member` and `make_old_member` (demo customers only). New screenshot `home-checklist-phone-light.webp` and a section in the Home guide.
- Checks: `test_home.py` 30 tests (11 new for the checklist and new member, including the 20 day customer), `useHome.test.ts`, `e2e/home.spec.ts` 7 tests (a new customer sees four items, saving notification settings ticks the second, dismiss, a 60 day customer), `ruff` and `vue-tsc` clean.
