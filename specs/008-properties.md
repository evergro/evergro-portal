# Properties

Date: 2026-11-23
Status: **Done** (2026-11-29, changed after review the same day).

## Problem

A customer can have more than one property. Each has an address, a photo, a plan with a price per visit, and a last visit. None of it is real today.

## Goal

Account > My properties lists the customer's properties. Opening one shows its plans, last visit, access notes and photo, and lets the customer edit the access notes.

## What the mockup has

`Property` type: `id`, `address`, `photo`, `lastVisit`, `plan { name, frequency, pricePerVisit }`. Routes: `/portal/account/properties` and `/portal/account/properties/:id`.

The list card shows the photo, the plan name as a badge, the address, the plan frequency and the last visit. The detail (`PropertyView`) shows only the address and one "Active plan" block (name, frequency, price per visit). It has no photo, last visit or access notes yet: Phases 3 and 4 add them in the same card style. Both views still read the mock through `services/api`.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | A property is | An `Address` linked to the customer through the standard link row. Decided 2026-11-29 after review: a `Billing` address is left out when the customer also has an address of another type, unless a running plan points at it. A billing address is where invoices go, not a garden, but a customer with only billing addresses (all of them on `evergro.local` today) still sees them, and no plan disappears |
| 2 | Address text | `address_line1` and, when set, `address_line2` (the suburb), else `city` |
| 3 | Photo | The existing `Address.image` field (Attach Image, label "Address Image"), moved into the portal fixtures. A placeholder shows when empty. Decided 2026-11-29: it was added by hand before the `custom_` rule, one address already has a photo in it, and `get_private_image` already serves it, so a second photo field would only duplicate it |
| 4 | Access notes | New custom field `Address.custom_access_notes`. The customer can edit it. The crew sees it |
| 5 | Plans | Every running `Subscription` (status Trialling, Active, Past Due Date or Unpaid) whose new field `custom_service_address` points at the address. One entry for each plan row, with the subscription's status (shown as Trial, Active, Payment overdue, Unpaid). Name from the `Subscription Plan`'s `plan_name`. Frequency comes from the plan's `custom_visits_per_month` (exists, spec 006). Decided 2026-11-29: show every running plan, because one address can have several (customer GM2423HF has two Active and one Unpaid on its only address). Cancelled and Completed are not shown |
| 6 | Frequency text | 4 visits a month is "Weekly", 2 is "Every 2 weeks", 1 is "Monthly". Any other number is "N visits a month". Decided 2026-11-29: `custom_visits_per_month` is required and at least 1 on every Subscription Plan, so a plan always has a frequency. An old plan saved with 0 shows no frequency |
| 7 | Price per visit | Not shown and not sent. Decided 2026-11-29 in review: customers do not see what a visit costs |
| 8 | Last visit | The latest completed `Service Visit` for the address |
| 9 | No plan | The plan block is hidden and the property still shows |
| 10 | Type | `Property.plan` becomes `plans: PropertyPlan[]` (empty when none), `PropertyPlan` being `{ id, name, frequency, status }`. `id` is the plan row, because one property can run the same plan twice. The phone card's badge and frequency use the first plan. The laptop row and the detail list every plan |
| 13 | Desktop layout | Decided 2026-11-29 in review: the desktop must not be an enlarged phone. List: one wide row per property, photo left, street and suburb with every plan and status, last visit right. Detail: the photo as a wide banner, the street in large type, plans on the left and the access notes in a column on the right that stays in view. Phones keep the mockup's cards |
| 11 | Address text in one place | `get_property_text` in `portal/services/visits.py` (spec 006, `address_line1` and `city`) is changed to Decision 2 and shared, so a visit and a property show the same text. `address_line2` is empty on every address today, so nothing on screen changes |
| 12 | Old method | `get_addresses` in `portal.api.portal` is removed in Phase 2. Nothing calls it, and it returns every Address field |

## Code

```python
# portal/api/portal.py
@frappe.whitelist()
def get_properties() -> list[dict]:
	return properties.list_properties(get_customer_for_session())


@frappe.whitelist()
def get_property(property_id: str) -> dict:
	customer = get_customer_for_session()
	properties.assert_owns_property(property_id, customer)
	return properties.get_property(property_id)


@frappe.whitelist(methods=["POST"])
def update_access_notes(property_id: str, notes: str) -> dict:
	customer = get_customer_for_session()
	properties.assert_owns_property(property_id, customer)
	return properties.update_access_notes(property_id, notes)
```

```python
# portal/services/properties.py (ownership through the standard link row)
def assert_owns_property(address: str, customer: str) -> None:
	is_linked = frappe.db.exists(
		"Dynamic Link",
		{"parenttype": "Address", "parent": address, "link_doctype": "Customer", "link_name": customer},
	)
	if not is_linked:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
```

```ts
// frontend/src/data/useProperties.ts
export const useProperties = () =>
  createResource<Property[]>({ url: `${config.apiPath}.get_properties`, method: "GET", auto: true });
export const useProperty = (propertyId: () => string) =>
  createResource<Property>({
    url: `${config.apiPath}.get_property`,
    method: "GET",
    makeParams: () => ({ property_id: propertyId() }),
    auto: true,
  });
```

## Phases

### Phase 0: facts

- Read `PropertiesView` and `PropertyView` and list their fields. Reuse or replace the existing `get_addresses` method.
- For two test customers, record their `Address` rows and the `Dynamic Link` rows. Check how existing subscriptions relate to a property today.
- Check that `Subscription Plan` has `cost` and that the plan names match what the mockup shows.

### Phase 1: custom fields and fixtures

- Add `Address.custom_access_notes` and `Subscription.custom_service_address` as fixtures, and add the existing `Address-image` to the fixture filter (Decision 3). Run `bench migrate`. Backend test: the three fields exist after a fresh migrate.
- Fill the fields for the test customers in `portal/tests/e2e_seed.py`: a second address for `E2E Schedule Customer`, its subscription pointed at the first address, and a second running subscription on one address for the several-plans case.

### Phase 2: list

- `list_properties` and `useProperties`. Backend tests: two properties, no property, another customer's property not included. Playwright: the list shows the test addresses.

### Phase 3: detail

- `get_property` with plans, last visit and notes. Backend tests: property with one plan, with two, with none, a Cancelled plan not shown, a plan with 0 visits a month, with no completed visit, another customer's id gives "not found". Frequency and price per visit tests for 4, 2, 1 and 3 visits a month, and qty 2.
- Playwright: open a property and see its plans.

### Phase 4: edit access notes

- `update_access_notes` with a length limit. Backend tests: save, too long, another customer's property refused. Playwright: edit, save, refresh, the notes remain.

### Phase 5: docs

- Screenshots in `docs/`. Document the fields staff must fill so the portal shows a plan: the address link and the plan's visits a month.

## Tests

- Backend: `portal/tests/test_properties.py`.
- Playwright: `e2e/properties.spec.ts`.

## Out of scope

- Adding, removing or moving a property. That is a sales action.
- Changing the plan.

## Open questions

None.

## Progress

- [x] Phase 0 (2026-11-29)
  - Views: see **What the mockup has**. `getProperties` and `getProperty` in `services/mockApi.ts` hold two sample properties ("Garden Care", Every 2 weeks, R650; "Lawn Essentials", Monthly, R480).
  - `get_addresses` exists but nothing calls it, and it returns whole Address documents (`as_dict`). Removed in Phase 2 (Decision 12).
  - Site: 6 addresses, each linked to exactly one customer through a `Dynamic Link` row; no address is shared by two customers and none is unlinked. No customer has two addresses yet, so Phase 1 makes the second one for the test customer. All 6 are `Billing`, none has `address_line2`, all have `city`.
  - Test customers: `E2E Schedule Customer` has one address (`E2E Schedule Customer-Billing`, 24 Jacaranda Lane, Johannesburg), one Active subscription `ACC-SUB-2026-00005` on "Weekly Lawn Care R800" (qty 1) and 15 completed visits, the last on 2026-11-23. `Demo Estate` and `Demo Gardens` each have one address and no subscription or visit (the "no plan" case). `GM2423HF` has one address and two Active, one Unpaid, one Cancelled and one Completed subscription.
  - How subscriptions relate to a property today: they do not. `Subscription` has no address field (only `party`, `company`, tax templates, cost center). The only link is through `Service Visit`, which has `address` and `subscription`; on the site each visit's address and subscription go together. Every subscription has exactly one plan row.
  - `Subscription Plan`: both plans have `cost` (`price_determination` Fixed Rate, billed monthly). "Weekly Lawn Care R800" costs R800 with 4 visits a month (R200 a visit). "Weekly Maintenance" costs R25 with `custom_visits_per_month` 0. The names differ from the mockup's ("Garden Care", "Lawn Essentials"); the portal shows the real `plan_name`.
  - Changed from the plan: no `custom_photo`. `Address.image` exists (added by hand 2026-10-07, no module, in no fixture), one address uses it, and `get_private_image("Address", name)` already serves it with an ownership check (tested in `test_api_guard.py`). Phase 1 adds it to the fixtures instead (Decision 3). So Phase 1 adds two new fields, not three: `Address.custom_access_notes` and `Subscription.custom_service_address`.
  - Changed from the plan: several plans per property (Decisions 5 and 10), price per visit includes `qty` (Decision 7), other and zero visit counts (Decision 6), one shared address text (Decision 11).
- [x] Phase 1 (2026-11-29)
  - Fixtures: `Address-image` (adopted, unchanged), `Address-custom_access_notes` (Small Text, after the photo) and `Subscription-custom_service_address` (Link Address, after Party). The three entries were appended to `custom_field.json`; `export-fixtures` reorders the whole file, so its output was not kept as is.
  - Added (not in the plan): `EvergroSubscription.validate` refuses a Service Address that is not linked to the subscription's customer ("Service Address ... is not an address of ..."). Otherwise one customer's plan could show on another customer's property. The check lives in `portal/services/properties.py` (`validate_service_address`, `is_customer_address`, `assert_owns_property`).
  - Changed from the plan: Trialling counts as running too (ERPNext v15 statuses are Trialling, Active, Past Due Date, Unpaid, Cancelled, Completed). A plan on trial is still the customer's plan.
  - Demo data: `seed_properties` in `portal/tests/e2e_seed.py` (run after `seed_schedule`). `E2E Schedule Customer` gets a second address (8 Oxford Road, Rosebank, no photo, notes or plan). The first gets a photo, access notes and a second running plan, "Monthly Garden Care R600" (1 visit a month), next to its "Weekly Lawn Care R800". Running it again puts back the notes. `get_address` and `get_subscription` in the seed now take the oldest row, so visits keep using the first address and plan.
  - Tests: `test_properties.py` 5 (the three fields exist and are fixtures, own address saves, another customer's address is refused, no address saves). With the check removed, the refusal test fails. `ruff` clean, `test_subscription_override` and `test_service_visit` pass.
- [x] Phase 2 (2026-11-29)
  - `get_properties()` in `portal.api.portal` and `list_properties` in `portal/services/properties.py`: the customer's addresses through the `Dynamic Link` rows, oldest first, disabled ones left out. `get_addresses` is gone (Decision 12).
  - Changed from the plan: the list needs each card's plan and last visit, so the whole `Property` is built here (`build_property`); Phase 3 only adds `get_property` and the detail screen. `Property` is now `id`, `address`, `photo` (or `null`), `lastVisit` (or `null`), `plans` (`PropertyPlan[]`) and `accessNotes` (or `null`), in `types/index.ts` and `keys.json`.
  - Shared, not copied: `get_property_text` moved from `visits.py` to `properties.py` and follows Decision 2, so visits use it too. The monthly price sum moved out of `VisitBudget` into `get_monthly_amount` and `is_monthly` in `visit_budget.py`, so price per visit and visit revenue come from one place. `get_image_url` in `profile.py` takes a doctype and a name, so a private Address photo goes through `get_private_image` the same way as the profile picture.
  - Frontend: `useProperties()` in `src/data/useProperties.ts`. `PropertiesView` reads it inside `AsyncState`. The card shows the photo or a leaf placeholder (`PropertyPhoto.vue`), the first plan's name as the badge with "+1" for each further plan, its frequency (or "No plan"), and the last visit (or "No visits yet"). `PropertyView` got a stopgap loop over `plans` until Phase 3.
  - The property id in the URL is the `Address` name, which Frappe builds from the address title (often the customer's name). Accepted: it is the customer's own name in their own URL, and the address itself is not in it.
  - Tests: backend 7 more in `test_properties.py` (the type's keys, two properties oldest first with both address texts, none, another customer's not listed, disabled not listed, a visit shows the same address text, guest refused), 12 in all. Vitest `useProperties.test.ts`. Playwright `e2e/properties.spec.ts`: the list shows both demo properties, the first with its badge, frequency, last visit and photo, the second with "No plan", "No visits yet" and the placeholder. `test_visits_api`, `test_home`, `test_profile`, `test_profile_picture`, `test_api_guard` and `test_service_visit` still pass.
- [x] Phase 3 (2026-11-29)
  - `get_property(property_id)` in `portal.api.portal`: `assert_owns_property` first (not linked, missing, empty or disabled all give "Not found"), then the same `build_property` as the list.
  - Frontend: `useProperty(id)` in `src/data/useProperties.ts`. `PropertyView` reads it inside `AsyncState`, and "We couldn’t find that property." for `DoesNotExistError`, as the visit detail does. Cards: the photo (or the leaf placeholder) with the address and "Last visit ..." (or "No visits yet"); one "Active plan" card for each plan with Frequency and Per visit (hidden when `null`); "No plan on this property" with a Contact us link to Support when there is none; and "Access notes" (or "No access notes yet."), read only until Phase 4.
  - Tests: backend 13 more in `test_properties.py` (one plan, two plans in start order, none, Cancelled hidden, a plan on another property hidden, 2, 1 and 3 visits a month give "Every 2 weeks" R250, "Monthly" R300 and "3 visits a month" R300, qty 2 doubles the price, 0 visits a month gives only the name, last visit is the latest Completed at this address, no completed visit gives `null`, notes and a private photo URL, another customer's property and a missing, empty or disabled one are not found), 25 in all. Mutation checks: without the status filter the Cancelled test fails, and without the quantity the qty test fails. Vitest `useProperty`. Playwright 3 more: open a property and see both plans with prices, the last visit, the notes and the photo loading through `get_private_image`; the second property says "No plan on this property"; another customer gets "We couldn’t find that property."
- [x] Phase 4 (2026-11-29)
  - `update_access_notes(property_id, notes)` in `portal.api.portal`, POST: ownership first, then `properties.update_access_notes`. Spaces at both ends are removed and empty clears the notes. It saves through the `Address` document (`ignore_permissions`, because a Website User may not write Address), so Frappe cleans out HTML and the change shows in the Address's history. It answers with the whole `Property`.
  - Changed from the plan: the length limit is a setting, not a number in the code (global rule). New field `max_access_notes_length` (Int, default 500) on `Evergro Portal Settings`, in a Properties section. Over it: `AccessNotesTooLong`, "Keep the access notes to 500 characters." Patch `set_access_notes_limit` gives settings that were already saved the default. It is safe to run twice and leaves a value staff set alone. Found while testing it: `frappe.db.exists("Singles", ...)` does not look in `tabSingles`, so the patch asks the table directly.
  - Frontend: `useUpdateAccessNotes()` and `AccessNotes.vue`. The card has **Edit**, which opens a textarea with the saved notes, "The crew sees these notes before every visit.", **Cancel** and **Save notes**. A refusal shows under the textarea and keeps the text. After saving, the screen uses the property the server sent back and shows "Access notes saved". Empty notes say "No access notes yet. Tell the crew about gate codes, pets or where to park."
  - Tests: backend 7 more (save with spaces trimmed, empty clears, exactly the limit saves and one more is refused, a `<script>` is cleaned out, another customer's property refused and left unchanged, POST only, the patch fills 0 with 500 and keeps 800 on a second run), 32 in all. Vitest `AccessNotes.test.ts` 3 (opens with the saved notes, sends property id and notes and emits the saved property, shows the refusal and keeps the text). Playwright 2 more: edit, save, refresh and the notes remain (the test puts the demo notes back after); 5000 characters are refused with the message and nothing changes. The "another customer" test now logs in the second customer in a browser context of its own: with `clearCookies` the first login sometimes survived and `/login` went straight to the portal.
- [x] Phase 5 (2026-11-29)
  - New guides: `docs/guides/see-your-properties.md` (customers: the list, a property, editing the access notes, with the messages they see) and `docs/guides/set-up-a-property.md` (staff in Desk: link the address to the customer, photo and notes, **Service Address** on the subscription, **Visits per month** on the plan, which statuses show, and the error for another customer's address). `docs/index.md` lists both. `docs/reference/doctypes.md` has the three fields, the new setting and the Subscription override's second job. `docs/reference/api.md` got `get_properties`, `get_property` and `update_access_notes` in Phases 2 to 4.
  - Screenshots, light only like the other guides: `properties-phone`, `properties-laptop`, `property-phone`, `property-notes-phone`, `property-laptop` and `subscription-service-address-desk`, from the new `e2e/docs-screenshots-properties.spec.ts` (runs only with `E2E_SCREENSHOT_DIR`). The demo photo is now a drawn striped lawn (`make_lawn_png` in the seed) instead of a flat green square. The laptop detail is taken at 1280 by 1060, not as a full page, because a full-page shot moves the fixed side menu down.
  - Found in the full run: `test_api_guard` requires every method with an `_id` argument to be listed with a cross-customer test. `get_property` and `update_access_notes` were added to `OWNERSHIP_TESTED` with a test each. It should have been caught in Phase 3; the targeted runs did not include that module.
  - Full runs: backend 201 passed, Vitest 84 passed, Playwright 77 passed and 19 skipped (screenshot specs and logins not set on this machine), `ruff` and `vue-tsc` clean.
- [x] Review (2026-11-29), with the owner's test customer GM2423HF (Gomolemo)
  - Reported: the Unpaid subscription did not show, there was no frequency, price per visit should not be shown, and the desktop felt like an enlarged phone.
  - Root causes: the Unpaid plan was returned, but GM2423HF runs "Weekly Maintenance" three times on one address (two Active, one Unpaid), so the screen showed three identical cards with no status. They were also keyed by plan name, so Vue had duplicate keys. The plan had `custom_visits_per_month` 0, so no frequency.
  - Changed: `PropertyPlan` lost `pricePerVisit` and gained `id` (the plan row) and `status` (Decisions 7 and 10). The status shows on every plan in the customer's words (`propertyText.ts`). The price refactor in `visit_budget.py` (`get_monthly_amount`, `is_monthly`) was reverted, as nothing else needed it.
  - Changed: Visits per month is required (fixture `reqd`) and at least 1 (`validate_visits_per_month` on Subscription Plan `validate` in `hooks.py`). Frappe's required check lets 0 through, so the hook is what stops 0. "Weekly Maintenance" on `evergro.local` was set to 4.
  - Changed: the desktop layout (Decision 13), designed with the frontend-design skill inside the existing brand tokens and Manrope. Section labels on these screens are sentence-case headings ("Your plans", "Access notes") instead of uppercase eyebrows. The street headline on the desktop detail is 40px (`lg:text-[2.5rem]`), because frappe-ui's `text-4xl` is only 24px.
  - Found while checking it: frappe-ui gives every text size `font-weight: 420`, so any responsive size such as `md:text-xl` came after `font-black` in the CSS and made bold headings thin from that width up. It showed on the desktop page header title on every screen, and in 24 places in the app. Fixed at the root in `tailwind.config.js` (the sizes keep their size, line height and spacing, without the weight) with `font-weight: 420` set once on `body`, so text without a weight class looks as before.
  - Tests: backend `test_properties.py` 35 (plan keys and no price, the same plan twice with its own status and id, Trialling, Past Due Date and Unpaid shown, frequencies, an old plan with 0 shows none, a plan with 0 or no visits a month cannot be saved, the field is required). With the hook removed, the 0 test fails. Vitest `propertyText.test.ts` 3. Playwright: plans show status and no price on the detail, the laptop row lists every plan, a phone card shows "Weekly Lawn Care R800 +1". Guides, alt text and the five customer screenshots were redone.
- [x] Billing addresses (2026-11-29, branch `fix/008-billing-address-properties`)
  - Reported: customer IA4853ST would see its billing address, 101 Stamvrug Street, as a second property with "No plan".
  - Changed: `list_properties` keeps an address through `is_property` (Decision 1). The detail and the access notes still open a hidden billing address by its id, since it is still the customer's own; nothing links to it.
  - Tests: `test_properties.py` 2 more, 37 in all: a billing address is hidden next to a Shipping one, and a billing address with a running plan stays. With the rule removed the first fails, and without the plan exception the second fails. `test_api_guard`, `test_visits_api` and `test_home` pass. `make_address` in `visit_utils.py` takes an `address_type`.
  - Docs: a note in `docs/guides/set-up-a-property.md` tells staff to give the garden another Address Type. No screen changes, so no new screenshots.
