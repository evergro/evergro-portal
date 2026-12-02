# Customer API and security

Date: 2026-11-23
Status: **Done on evergro.local.** Every data spec depends on this one.

## Problem

The screens call functions in `mockApi.ts`. The real methods must return the same data or similar, only ever for the logged-in customer. Today nothing works out who the customer is, and nothing checks that a requested record belongs to them.

## Goal

- Every method in `portal.api.portal` works out the customer from the session.
- One login can be linked to several customers (a person with a personal account and a business account, each billed on its own invoices). One customer is active at a time, the customer can be switched, and every method serves the active one only.
- Every method that takes a `name` or `id` checks the record belongs to that customer, and answers "not found" otherwise.
- Every response has the exact/similar shape of `src/types/index.ts`.
- A guest cannot call any of these methods.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Customer lookup | `get_parents_for_user("Customer")` from `erpnext.controllers.website_list_for_contact`. It reads the `Portal User` rows on the Customer for `frappe.session.user`. The user's customers are the ones that are not disabled. With one, that is the customer. With several, the active one is the user default `portal_customer` if it is still one of theirs, else the first by name. No customer gives a clear error |
| 1a | Switching | `switch_customer(customer)` checks the customer is one of the user's, stores it as the user default `portal_customer` (so it is remembered at the next login) and answers "not found" for any other. `get_customers()` lists the user's customers and marks the active one. The client never says which customer it is: it can only ask to switch, and the server checks. The screen shows a switcher only when there is more than one customer, and reloads after a switch so no data from the other customer stays on screen |
| 1b | Cache | A customer's data is never kept in the browser cache between page loads (no `cache` option on customer resources), because the cache is not keyed by customer. A later spec may add a key |
| 2 | Ownership | `assert_owns(doctype, name)` for every record id the client sends. A record that is not theirs gives "not found", so ids cannot be guessed |
| 3 | Guests | Methods use `@frappe.whitelist()` with no `allow_guest`. Only `portal.api.promo` has guest methods, and each is read-only config or rate limited |
| 4 | File layout | `portal/api/portal.py` holds the thin whitelisted functions. Logic lives in `portal/services/<topic>.py` (visits, properties, payments, profile, notifications, referrals, support), each under 500 lines |
| 5 | Response shape | The `types/index.ts` shape, in camelCase. Serializers in `portal/services/serializers.py` build it. Dates come twice: a display string (`"18 June 2025"`) and `isoDate` |
| 6 | Errors | `frappe.throw` with a plain English message and a Frappe exception class (`PermissionError`, `DoesNotExistError`, `ValidationError`) |
| 7 | Frontend | A composable for each kind of data in `src/data/`, using `createResource` with `method: "GET"` for reads and `.submit()` for writes |

## Code

```python
# portal/services/customer.py
import frappe
from erpnext.controllers.website_list_for_contact import get_parents_for_user
from frappe import _


def get_customer_for_session() -> str:
	customers = get_parents_for_user("Customer")
	if len(customers) != 1:
		frappe.throw(_("Your login is not linked to one customer account."), frappe.PermissionError)
	return customers[0]


def assert_owns(doctype: str, name: str, customer: str, customer_field: str = "customer") -> None:
	if frappe.db.get_value(doctype, name, customer_field) != customer:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
```

```python
# portal/api/portal.py: every method has this shape
import frappe

from portal.services import visits
from portal.services.customer import get_customer_for_session


@frappe.whitelist()
def get_visits(month: str | None = None) -> list[dict]:
	return visits.list_visits(get_customer_for_session(), month)
```

## Method map

The mock function names are from `mockApi.ts` and `promoApi.ts` at the time of review. Phase 0 checks them against the file and fills the last column.

| Mock function | Real method | Spec | Real source |
| :--- | :--- | :--- | :--- |
| `getCustomer` | `get_profile` | 007 | User (the person), Customer (name and since) |
| `updateCustomer` | `update_profile` | 007 | User |
| (none) | `update_password` | 007 | User |
| `getVisits` | `get_visits` | 006 | Service Visit |
| `getVisit` | `get_visit` | 006 | Service Visit |
| `getNextVisit`, `getLastVisit` | `get_next_visit`, `get_last_visit` (or one `get_home`) | 005 | Service Visit |
| `getProperties`, `getProperty` | `get_properties`, `get_property` | 008 | Address, Subscription |
| (none) | `update_access_notes` | 008 | Address |
| `getTransactions` | `get_transactions` | 009 | Sales Invoice, Payment Entry |
| `getActiveCard` | `get_payment_method` | 009 | Paystack Customer Authorization |
| `getCheckoutOrder`, `payCheckoutOrder` | `get_checkout_order`, `start_invoice_payment` | 009 | Sales Invoice, `frappe_paystack` |
| (none) | `start_card_update` | 009 | `frappe_paystack` |
| `getNotificationSettings`, `saveNotificationSettings` | `get_notification_settings`, `save_notification_settings` | 011 | Customer Notification Setting |
| `getReferral` | `get_referral` | 010 | Customer Referral, Customer |
| `getSupport` | `get_support` | 012 | Evergro Portal Settings |
| Promo functions | `portal.api.promo.*` | 013 | See spec 013 |
| (none) | `get_customers`, `switch_customer` | 003 | Portal User on Customer, user default `portal_customer` |
| `logout` (client only) | `logout` (standard Frappe) | 002 | Session |

## Phases

### Phase 0: facts

- In the bench console, run `get_parents_for_user("Customer", "<test customer email>")`. Record the result for a customer with a login. Check how the `Portal User` rows were created.
- List every exported function in `mockApi.ts` and `promoApi.ts`. Fix the method map above.
- Record whether any real method already exists in `portal/api/portal.py`. Reuse it. Do not duplicate it. On 2026-11-27 it had `_get_customer` (finds the customer through `Contact Email`, not `Portal User`), `get_profile`, `update_profile`, `get_private_image`, `get_addresses`, `get_invoices`, `get_payment_methods`, `set_default_payment_method` and `remove_payment_method`. The last two break the one-card rule (spec 009) and go when spec 009 replaces them. Check that every customer has a `Portal User` row before you switch the lookup.
- Create two test customers with portal users and one with none, as fixtures for the tests (`portal/tests/utils.py`: `make_customer_with_login(email)`).

### Phase 1: customer from the session

- Add `portal/services/customer.py`. Backend tests: a customer's user gets their customer, a user with no customer gets the clear error, a user linked to two customers gets the clear error, a guest is refused.
- Mutation check: change `assert_owns` to always pass, confirm the cross-customer test fails, restore it.

### Phase 2: profile end to end

- Implement `get_profile` (spec 007 holds the fields) and `useProfile`. The shell header and the Account screen read the same resource, so one request serves both.
- Backend test for the response shape against `types/index.ts` field names. Vitest for the composable with a fake `fetcher`.
- Hand check: log in as two customers, and each sees their own name.

### Phase 3: guard test for every method

- A test walks every function in `portal.api.portal` and fails if it is whitelisted with `allow_guest`. A second test calls each method as a guest and expects a refusal.
- For each method with a `name` or `id` argument, one test asks for the other customer's record and expects "not found".

### Phase 4: serializers and date format

- `serializers.py` builds each type. A test per serializer compares the keys with the TypeScript type, read from a JSON list of keys kept next to the type.
- Dates: display `dd MMMM yyyy` and an `isoDate`. One shared function. Test it for a leap day and the year end.

### Phase 5: one login, several customers

- Backend: `get_customer_for_session` returns the active customer; with no choice it is the first by name; a choice that is no longer theirs falls back to the first; a disabled customer is skipped. `get_customers` and `switch_customer` in `portal.api.portal`. `switch_customer` answers "not found" for a customer that is not theirs, and cannot be used by a guest.
- Backend: with two customers, `get_profile` and the other methods return the active one's data, and after `switch_customer` the other's.
- Frontend: type `CustomerAccount`, composable `useCustomers`, a `CustomerSwitcher` that shows only for more than one customer, in the header and on the Account screen. After a switch the page reloads. Remove the `cache` option from `useProfile`.
- Playwright: a login with two customers sees the switcher, switches, and the name changes. A login with one customer sees no switcher.
- Hand check: log in as a person with a personal and a business customer, switch both ways, and each sees only that customer's name.

### Phase 6: the profile is the person, and the screen shows which customer

Settled 2026-11-28. The person is the `User`. The customer is what they are acting for. One person, one name and one photo, whichever customer is active.

- Profile fields from the `User`: `name` (`full_name`), `firstName` (`first_name`), `email`, `phone` (`mobile_no`, else `phone`), `birthday` (`birth_date`), `image` (`user_image`). From the active customer: `customerName` and `since`. The `Contact` is no longer read for the profile, and `Contact-custom_birthday` leaves the fixtures (the field and its data stay on the site).
- `update_profile(phone, birthday)` writes the `User`. The name arguments go (the name is read only, spec 007).
- `get_private_image` serves the session user's own `User` photo and the customer's `Address` photos. A public photo is used as is.
- A patch copies `Contact` birthday, mobile and photo into the matching `User` field, only where the `User` field is empty. It never overwrites and never touches the `Contact`. Safe to run twice. Decided with the owner.
- Greeting: "Hi" and the user's first name, the same for every customer. Header and Account show the user's name, with the customer's name under it, and keep the photo.
- Avatar: the `frappe-ui` `Avatar`, which shows the photo and falls back to initials when there is no photo or the photo fails to load. This replaces `UserAvatar.vue`, which showed a broken image.
- Switching: a full screen loading view that names the customer, kept across the reload, and removed once the profile and the customer list have loaded.
- Tests: backend for each source, the patch (copies blanks, keeps existing values, runs twice), `update_profile`, and the image rules. Vitest for the loading view. Playwright: after a switch the person's name is the same and the customer name under it changes.
- Hand check: a person with two customers and a photo switches and keeps the photo and name. A person with no photo, and one whose photo link is broken, see their initials.

## Tests

- Backend: `portal/tests/test_customer_lookup.py`, `test_api_guard.py`, `test_serializers.py`.
- Vitest: each composable against a fake fetcher.

## Out of scope

- The methods for each feature (their own specs).
- Caching and offline use.

## Open questions

None. Settled 2026-11-28: a person can have several customers, and one customer can have several service addresses (spec 008) that are paid on one invoice. See Decisions 1 and 1a and Phase 5.

## Progress

- [x] Phase 0 (2026-11-28). Findings:
  - `get_parents_for_user` takes one argument in ERPNext 15, `parenttype`, and reads `frappe.session.user` itself. The spec called it with two, so Decision 1 and the code block are fixed. Called as the portal user it returns that user's one customer.
  - `evergro.local` has one customer. It has one `Portal User` row, a `Contact Email` row for the same address, no user shared by two customers, and no customer without a `Portal User` row, so switching the lookup from `Contact Email` to `Portal User` loses nobody here. Check production before deploy: every customer needs a `Portal User` row (about 17 customers).
  - The mock functions are exactly the ones in the method map. Nothing is missing from it.
  - Existing methods in `portal/api/portal.py`: `get_profile` (reshaped in spec 002), `update_profile`, `get_private_image`, `get_addresses` (returns the whole Address doc, so it is replaced by `get_properties` in spec 008), `get_invoices`, `get_payment_methods`, `set_default_payment_method` and `remove_payment_method` (gone in spec 009). The frontend calls none of them except `get_profile`. They all find the customer with `_get_customer` (Contact Email) and the last two answer "Not permitted" instead of "not found".
  - `Service Visit` and `Customer Notification Setting` do not exist yet (specs 006 and 011).
  - Fixtures: `portal/tests/utils.py` has `make_customer_with_login(email)` and `make_user_without_customer(email)`. Tests build any second customer with the first helper. A test transaction rolls them back.
- [x] Phase 1 (2026-11-28). `portal/services/customer.py` has `get_customer_for_session()` and `assert_owns()`. Differences from the plan: a guest gets its own message ("Please log in.") before the lookup, and `assert_owns` also says "not found" for an empty name. `portal/tests/test_customer_lookup.py` has 8 tests: own customer, two users get their own, no customer, two customers, guest, and three for `assert_owns`. Mutation check: with `assert_owns` forced to pass, 2 tests fail, and with it restored all 8 pass. `_get_customer` in `portal/api/portal.py` still uses `Contact Email`. It moves to the new lookup in Phase 2, with the profile.
- [x] Phase 2 (2026-11-28). `portal/services/profile.py` builds the profile and finds the Contact for the login and customer. `get_profile` and `_get_customer` in `portal/api/portal.py` now use `get_customer_for_session()` (the `Portal User` rows), so the old `Contact Email` lookup of the customer is gone. Differences from the plan:
  - Name and `since` come from the Customer (`customer_name`, `creation`) as spec 007 says. The picture is still the Contact's photo, as built in spec 002 on request, not `User.user_image` from spec 007 Decision 1. Spec 007 must settle which one stays. `since` keeps the mockup format `March 2022`.
  - `useProfile` is one shared resource, so the header and Account use one request (checked: one `get_profile` request on `/portal`).
  - The response keys are listed in `frontend/src/types/keys.json`, which the backend test reads. Phase 4 adds the check that the file matches `types/index.ts`.
  - Tests: `portal/tests/test_profile.py` (own name for each of two customers, keys, initials, no customer, guest) and `src/data/useProfile.test.ts` (fake fetcher, GET, one shared resource). Vitest needs `frappe-ui` inlined (`server.deps.inline`) because it ships extensionless imports.
  - Hand check: two temporary customers each saw only their own name (Alice and Bob) in separate browser sessions. Both and their contacts were deleted. Leftover auto-created `E2E` contacts from earlier test users were deleted too.
- [x] Phase 3 (2026-11-28). `portal/tests/test_api_guard.py` walks every whitelisted function in `portal.api.portal`. It fails when one allows guests, calls each as a guest and expects `PermissionError`, and fails when a method with a `name` or `id` argument is not in the list of methods that have a cross-customer test. Cross-customer tests: `set_default_payment_method`, `remove_payment_method`, and `get_private_image` for a Contact and an Address all answer "not found" for another customer's record. Differences from the plan:
  - `set_default_payment_method` and `remove_payment_method` use `assert_owns`, and `get_private_image` answers "Not found" (`DoesNotExistError`) where it said "Not permitted". Asking for a doctype it does not serve still says "Not permitted".
  - Mutation checks: with `allow_guest=True` on `get_invoices`, the guard test fails. With the ownership check removed from `set_default_payment_method`, its test fails. Both were restored.
  - Test fixtures are built once per test class, because the database is rolled back per class, not per test. Building them in `setUp` links a user to several customers.
- [x] Phase 4 (2026-11-28). `portal/services/serializers.py` has `serialize_customer`, `get_initials` and the shared `get_date_fields(value, display_key="date")`, which gives `{display_key: "04 June 2025", "isoDate": "2025-06-04"}` and `{}` for no value (so an optional date merges in with `**`). `profile.get_profile` now builds the response through `serialize_customer`. Differences from the plan:
  - Only the Customer serializer exists, because the other types have no real source yet (visits, properties and cards come in specs 005 to 011). Each of those specs adds its serializer and a test against `keys.json`.
  - `frontend/src/types/keys.json` lists the keys of every interface, written from `types/index.ts`. `src/types/keys.test.ts` (Vitest) fails when the two differ (checked by adding a field). The backend reads it through `get_type_keys()` in `portal/tests/utils.py`.
  - Dates use a two-digit day (`04 June 2025`), as the mockup does. Tests: leap day, last day of the year, first day of the year, a datetime, a named key, no value.
  - `docs/reference/api.md` is rewritten with the rules and the `get_profile` entry.
- [x] Phase 5 (2026-11-28, added after the open question was answered).
  - Backend: `portal/services/customer.py` has `get_customers_for_session()` (not disabled, by name), `get_customer_for_session()` (stored choice if still theirs, else the first by name, never an error for two customers) and `switch_customer_for_session()` ("not found" for a customer that is not theirs). `get_customers` and `switch_customer` (POST) are in `portal.api.portal`. The choice is the user default `portal_customer`, so it is remembered across logins. 10 new tests. Mutation checks: with the membership check removed from `switch_customer`, 4 tests fail. With the stored choice trusted without checking, 1 fails. Both restored.
  - A disabled customer is skipped. This was not in the plan. Without it a closed account would still open for the person.
  - Frontend: `CustomerAccount` type and keys, `useCustomers` and `switchCustomer` in `src/data/useCustomers.ts`, `CustomerSwitcher.vue` (a `frappe-ui` Dropdown, shown only for more than one customer) in the desktop header and, on phones, under the name on Account. A switch reloads the page. `useProfile` lost its `cache` option (Decision 1b). Vitest: the list is read with GET through one shared resource, and a switch calls the server and then reloads.
  - Playwright (`e2e/customers.spec.ts`): a login with one customer has no switcher, and a login with two switches both ways and keeps the choice after a refresh. All 17 browser tests pass.
  - Hand check: a person with a "Business Test Account" and a "Personal Test Account" saw only the active customer's name, and could switch both ways. The temporary customers were deleted.
  - Staff test login: user `e2e-staff@example.com` (System User, System Manager) on `evergro.local`. Its random password is in `~/.config/evergro/e2e.env`, outside the repo, and `playwright.config.ts` loads that file. The staff test now runs instead of skipping.
  - Also settled: a customer with several service addresses that are paid on one invoice is spec 008 (properties are Addresses of one Customer). It needs nothing here.
- [x] Phase 6 (2026-11-28). Built as written, plus:
  - Profile from the `User`: `get_profile` returns `name`, `firstName`, `email`, `phone`, `birthday`, `image` from the `User` and `customerName` and `since` from the active customer. The type `Customer` gained `firstName` and `customerName`. The `Contact` is no longer read, so `get_contact_name` and `_get_customer` are gone. `Contact-custom_birthday` is out of `fixtures` (`custom_field.json`, `hooks.py`). The field and its data are still on the site.
  - `update_profile(phone, birthday)` writes the `User` (POST). `get_private_image` serves the user's own photo (`doctype=User`, no name in the URL, because URLs reach server logs) and Address photos. Contact is no longer served.
  - Patch `portal.patches.copy_contact_profile_to_user`: fills blank `User` mobile, birthday and photo from the Contact, never overwrites, leaves the Contact alone, and gives a private photo its own File row for the user. 5 tests (fills blanks, keeps existing values, leaves the Contact, runs twice, private photo). With the "keep existing" check removed, 1 test fails. It has not been run on the dev site's real customer: it runs on the next `bench migrate`. Check production before that.
  - **Bug found and fixed:** `get_private_image` read `file_doc.content_type`, which a File does not have, so every private photo request failed. The new test for a private photo failed first, then passed after the fix (type from the file name). It also looks up the File by what it is attached to, so a copied photo cannot resolve to someone else's row.
  - Frontend: `UserAvatar.vue` is a thin wrapper around the `frappe-ui` `Avatar` (photo, initials on a missing or broken photo, Evergro colours). Header, Home and Account show the person's name with "Customer: <name>" under it, as a menu when there is more than one customer. Home greets with the first name. `SwitchingScreen.vue` covers the switch, survives the reload through `sessionStorage`, and leaves when the profile and the customer list have loaded (at least 500 ms). Vitest: 11 tests including the screen.
  - Playwright: 18 pass. The switch tests check the person's name stays the same while the customer under it changes, that it survives a refresh, and that the screen is gone afterwards. Env names changed (`E2E_CUSTOMER_NAME` is now the person's, `E2E_MULTI_NAME`, `E2E_MULTI_FIRST_CUSTOMER`, `E2E_MULTI_SECOND_CUSTOMER`).
  - Hand check in a browser: a private photo rendered through `get_private_image` and stayed through a switch. A broken photo link and no photo both show initials. The switching screen shows "Switching customer" and the new customer's name. After a reload there is a short blank page before the app mounts (the screen is drawn by the app). A server-rendered screen would close that gap if it shows.
