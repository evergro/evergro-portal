# Support

Date: 2026-11-23, changed 2026-11-27
Status: **Done.** Small. Contact details only, as in the mockup.

## Problem

The Support tab and the promo pages show a phone number and a WhatsApp number from fake data.

## Goal

The numbers come from the company record in ERPNext, so staff change them in one place without a developer.

## What the mockup has

`SupportView` calls the support loader and shows call and WhatsApp buttons. The promo pages (`PromoLandingView`, `QuoteRequestedView`) show the same numbers to guests.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Which company | The default company: `Global Defaults > default_company` (`Evergro` on `evergro.local`) |
| 2 | Phone | The standard `Company.phone_no` field |
| 3 | WhatsApp | New custom field `Company.custom_whatsapp` (Data, digits with country code, for example `27...`). Company has no standard WhatsApp field |
| 4 | Buttons | `tel:` link and `https://wa.me/<number>` link. A button whose number is empty is hidden. Owner decision 2026-11-30: the message button is labelled **WhatsApp us** because the owner prefers WhatsApp, and the phone number is no longer shown as text under the buttons (**Call us** already dials it) |
| 5 | Guests | A separate guest method that returns the same two numbers only |
| 6 | Tickets | Not in the mockup. A ticket form on `Issue` is a later spec |

## Code

```python
# portal/services/support.py
import frappe


def get_support() -> dict:
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	phone, whatsapp = frappe.db.get_value("Company", company, ["phone_no", "custom_whatsapp"])
	return {"phone": phone or "", "whatsapp": whatsapp or ""}
```

```python
# portal/api/portal.py
@frappe.whitelist()
def get_support() -> dict:
	return support.get_support()


# portal/api/promo.py
@frappe.whitelist(allow_guest=True)
@rate_limit(limit=30, seconds=60)
def get_public_support() -> dict:
	return support.get_support()
```

```ts
export const useSupport = () =>
  createResource<Support>({ url: `${config.apiPath}.get_support`, method: "GET", auto: true });
```

## Phases

### Phase 0: facts

- Record the default company, its `phone_no`, and that `Company` has no WhatsApp field yet. Read the `Support` type in `types/index.ts` and list its keys.

### Phase 1: field, method and Support tab

- Add `Company.custom_whatsapp` as a fixture. Fill it and `phone_no` on the default company. `get_support` returns the numbers.
- Backend tests: it returns the company values, an empty WhatsApp gives `""`, a guest is refused.
- Playwright: the Support tab buttons have the right `tel:` and `wa.me` links.

### Phase 2: guest method

- `get_public_support` with rate limiting. Backend test: a guest gets the two numbers and nothing else, and too many calls in a minute are refused.
- Playwright: the promo landing page shows the numbers.

### Phase 3: docs

- Screenshots in `docs/`. Document that staff change the numbers in Desk on the default **Company**.

## Tests

- Backend: `portal/tests/test_support.py`.
- Playwright: `e2e/support.spec.ts`.

## Out of scope

- Tickets, live chat and the chatbot.

## Open questions

None. Decided 2026-11-27: the numbers come from the default company.

## Progress

- 2026-11-30: Phase 0. Default company is `Evergro`. Its `phone_no` was empty and `Company` has no WhatsApp field. The `Support` type did not exist: `getSupport` was a mock returning `{ phone, whatsapp }`, so the type has those two keys.
- 2026-11-30: Phase 1 done. Fixture `Company-custom_whatsapp` (hand-appended to `custom_field.json` and listed in `hooks.py`), `services/support.py`, `get_support` (the API calls `get_customer_for_session` first, so a guest or staff user with no customer is refused when called directly, not only over HTTP), `Support` type and `keys.json`, `useSupport`, `SupportView` hides a button with no number and adds `rel="noopener"`. On `evergro.local` the numbers are filled (082 925 4447, 27829254447). Production: staff must fill both on the Evergro company in Desk after deploy. Tests: 4 backend, 2 Vitest, 2 Playwright (`e2e/support.spec.ts`, numbers set through `portal.tests.e2e_seed.set_support_numbers`).
- [x] Phase 0
- [x] Phase 1
- 2026-11-30: Phase 2 done. `portal/api/promo.py` with `get_public_support` (`allow_guest`, GET only, 30 calls a minute for each IP), `usePublicSupport`, and the three promo views (`PromoShell`, `PromoLandingView`, `QuoteRequestedView`) read it instead of the mock; a link with no number is hidden. Tests: 3 more backend (guest allowed, two keys only, the 31st call refused; the limiter counts by `form_dict.cmd`, which `set_user` resets, so the test sets it after) and one Playwright for `/promo`. Backend tests now run on `test-portal.local`.
- [x] Phase 2
- [ ] Phase 3
- 2026-11-30: Phase 3 done. Guide `docs/guides/get-help.md` with a phone screenshot (`support-phone-light.webp`, light only as the portal has no dark mode), `docs/reference/api.md`, `ARCHITECTURE.md`, `docs/index.md`, the tree. Statements checked in the running app. Production: after the deploy, staff fill **Phone No** and **WhatsApp number** on the Evergro company (the fixture adds the field on migrate).
- [x] Phase 3
- 2026-11-30: owner fix. The message button now reads **WhatsApp us** and the phone number text under the buttons is gone. Guide and screenshot updated.

### Handoff (2026-11-30, after the merge)

Spec 012 is squash merged into local `main` (`cabed1b`); the branch `feat/012-support` is kept. Next in lane B: spec 011 Notification settings (`feat/011-notification-settings` from `main`), then 005 Home Phase 4. Gotchas: run backend tests on `test-portal.local` (`bench --site test-portal.local run-tests --app portal --module ...`), and migrate both sites under the lock after a fixture or doctype change (`evergro.local` and `test-portal.local`). Build with `flock ~/frappe-bench/.claude/bench.lock bench build --app portal` (about 20 s) before Playwright, which uses `evergro.local`. `portal/api/promo.py` now exists. A rate limited guest method is tested by setting `frappe.form_dict["cmd"]` after `set_user`. `keys.json` needs a new entry for every interface added to `types/index.ts` (append by hand). Tests: 7 backend in `test_support`, `test_api_guard`, `test_fixtures`, 101 Vitest, typecheck and 3 Playwright pass; the full backend suite has not been run yet (once at the end).
