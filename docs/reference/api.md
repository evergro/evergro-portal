---
title: API methods
---
Every method the Vue app calls. Customer methods live in `portal.api.portal` and need a logged-in customer. The full planned list is the method map in [spec 003](../../specs/003-customer-api-and-security.md).

## Rules every method follows

- **The customer comes from the session.** The method finds the customers from the `Portal User` rows on the `Customer` for the logged-in user, leaving out disabled customers. One login can have several customers, for example a personal account and a business account that are billed separately. The active one is the one the person last chose with `switch_customer`, else the first by name. A login with no customer gets "Your login is not linked to a customer account." A guest gets "Please log in." Both are a `PermissionError` (HTTP 403).
- **Records that are not yours do not exist.** A method that takes a `name` or `id` answers "Not found" (HTTP 404) for another customer's record and for a missing one, so ids cannot be guessed.
- **No guests.** No method in `portal.api.portal` uses `allow_guest`. A test fails if one does.
- **The response has the keys of a type in `frontend/src/types/index.ts`.** Serializers in `portal/services/serializers.py` build it, and `frontend/src/types/keys.json` lists the keys that the tests compare.
- **Dates come twice.** `get_date_fields()` gives a display string like `04 June 2025` and `isoDate` like `2025-06-04`.

> **Note:** A new customer needs a row in the **Portal Users** table of their `Customer`, with their login's email. Without it, every method refuses them.

### get_customers

`portal.api.portal.get_customers()`

Returns the customers this login can use, by name, with the active one marked. GET. The account menu and the Account screen offer a switch only when there is more than one.

Response: a list of `CustomerAccount` (`id`, `name`, `isActive`) in `frontend/src/types/index.ts`.

### switch_customer

`portal.api.portal.switch_customer(customer)`

Makes one of the login's customers the active one, and remembers it for the next login (the user default `portal_customer`). POST. The screen reloads afterwards, so no data from the other customer stays on screen.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `customer` | string | The `id` from `get_customers`. Any other customer answers "Not found" |

> **Warning:** The browser cache is not keyed by customer, so customer data is read without the `cache` option. Do not add one until the key includes the customer.

### get_profile

`portal.api.portal.get_profile()`

Returns the logged-in person and the customer they are acting for. GET. Used by the account menu and Account through `useProfile`. The person is the `User`, so their name, phone, birthday and photo are the same whichever customer is active. The `Contact` is not used.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The person and the active customer come from the session |

Response: `Customer` in `frontend/src/types/index.ts`.

| Key | Source |
| :--- | :--- |
| `name` | `User.full_name` |
| `firstName` | `User.first_name`, else the first word of `full_name` |
| `customerName` | `Customer.customer_name` of the active customer. Shown under the name |
| `email` | The login |
| `phone` | `User.mobile_no`, else `User.phone` |
| `birthday` | `User.birth_date`, as `YYYY-MM-DD`, or empty |
| `since` | `Customer.creation` of the active customer, as `March 2022` |
| `avatar` | Initials of `name` |
| `image` | `User.user_image`, or `null`. A public photo is used as is. A private one is served by `get_private_image` |

The screen shows the photo, and the initials when `image` is `null` or the photo fails to load.

```ts
// frontend/src/data/useProfile.ts
const profile = useProfile();
```

### get_schedule_options

`portal.api.portal.get_schedule_options()`

Returns what the Schedule screen needs before it loads visits. GET.

Response: `ScheduleOptions` in `frontend/src/types/index.ts`.

| Key | Holds |
| :--- | :--- |
| `firstMonth` | `YYYY-MM`: the month the customer joined or of their first visit, whichever is earlier. The calendar goes no further back |
| `lastMonth` | `YYYY-MM`: the month of the last visit, or next month if that is later |
| `services` | `{ id, name }` for each service the customer has visits for, for the filter |
| `defaultVisitId` | The next upcoming visit, else the latest, or `null`. A laptop shows it when no visit is in the URL |
| `reviewUrl` | `custom_google_review_url` on the default Company, or `null`. A completed visit shows **Rate us on Google** with it |

### get_home

`portal.api.portal.get_home()`

Returns everything **Home** shows, in one request. GET. A new request each time Home opens, without the `cache` option.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The person and the active customer come from the session |

Response: `HomeData` in `frontend/src/types/index.ts`.

| Key | Source |
| :--- | :--- |
| `firstName` | The `User`'s first name, as in `get_profile`. The greeting says "Hi" and this |
| `nextVisit` | The earliest `Upcoming` visit from today, as a `Visit`, or `null` |
| `lastVisit` | The latest `Completed` visit, as a `Visit`, or `null` |
| `notice` | A `Rescheduled` visit from 7 days before its date until its new visit's date has passed, or a `Skipped` visit until 2 days after its date, as a `Visit`, or `null`. With several, the soonest date |

```ts
// frontend/src/data/useHome.ts
const home = useHome();
```

### get_visits

`portal.api.portal.get_visits(month=None, status=None, service=None, year=None, start=0, page_length=20)`

Returns the customer's visits. GET.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `month` | string | `YYYY-MM`. All visits of that month by date, for the calendar. Other text gives "Month must look like 2026-11." |
| `status` | string | One of the four statuses. Another word gives "Unknown status" |
| `service` | string | An `id` from `get_schedule_options` |
| `year` | string | For example `2026` |
| `start`, `page_length` | int | Paging for the list. At most 50 a page |

Without `month`, upcoming visits come first, soonest first, then the rest newest first.

Response: a list of `Visit` in `frontend/src/types/index.ts`.

```ts
// frontend/src/data/useVisits.ts
const { visits, hasMore, loadMore } = useVisitList(filters);
const monthVisits = useMonthVisits(month);
```

### get_visit

`portal.api.portal.get_visit(visit_id)`

Returns one visit. GET. Another customer's visit and a missing one both answer "Not found" (HTTP 404).

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `visit_id` | string | The `id` of a visit, for example `SV-2026-00101` |

Response: `Visit`. Every key is always there, with `null` for no value. `beforePhoto` and `afterPhoto` are private file URLs that Frappe serves only to the visit's customer and staff. `team` is the crew's first names ("Sipho and Thabo"). `newDate` and `newVisitId` point to the new visit of a rescheduled one. The budget and hours are never returned.

### get_properties

`portal.api.portal.get_properties()`

Returns the customer's properties for **Account > My properties**. GET.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The customer comes from the session |

Response: a list of `Property` in `frontend/src/types/index.ts`, oldest address first. A property is an `Address` linked to the customer. Disabled addresses are left out.

| Key | Source |
| :--- | :--- |
| `id` | The `Address` name |
| `address` | `address_line1`, then `address_line2` (the suburb) or, when that is empty, `city`. Visits show the same text |
| `photo` | `Address.image` as a URL, or `null`. A private file goes through `get_private_image` |
| `lastVisit` | The date of the latest `Completed` visit at this address, like "23 November 2026", or `null` |
| `plans` | One `PropertyPlan` for each plan row of a running `Subscription` (Trialling, Active, Past Due Date or Unpaid) whose `custom_service_address` is this address. Empty when none |
| `accessNotes` | `Address.custom_access_notes`, or `null` |

`PropertyPlan`: `id` is the subscription's plan row, so the same plan running twice gives two entries. `name` is the plan's `plan_name`. `frequency` is "Weekly" for 4 visits a month, "Every 2 weeks" for 2, "Monthly" for 1 and "N visits a month" otherwise, or `null` for an old plan saved without visits a month. `status` is the subscription's status: `Trialling`, `Active`, `Past Due Date` or `Unpaid`. What a visit costs is not sent: customers do not see a price per visit.

```ts
// frontend/src/data/useProperties.ts
const properties = useProperties();
```

### get_property

`portal.api.portal.get_property(property_id)`

Returns one property for **Property Details**, the same `Property` as in the list. GET.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `property_id` | string | The `Address` name. An address that is not linked to the active customer, is disabled or does not exist gives `DoesNotExistError` ("Not found"), so ids cannot be guessed |

```ts
const property = useProperty(() => route.params.id);
```

### update_access_notes

`portal.api.portal.update_access_notes(property_id, notes)`

Saves the access notes of one property. POST.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `property_id` | string | Checked like `get_property` |
| `notes` | string | Spaces at both ends are removed. Empty clears the notes. Longer than **Longest access notes** in `Evergro Portal Settings` (500 by default) is refused with `AccessNotesTooLong` (HTTP 417) |

Response: the whole `Property` as saved. The notes are saved through the `Address` document, so Frappe cleans out HTML and keeps the change in the Address's history.

### update_profile

`portal.api.portal.update_profile(phone, birthday=None)`

Saves the logged-in person's phone and birthday on their `User`. POST. Used by **Your Profile** through `useUpdateProfile`. The name and email cannot be changed here. Any other argument, such as a customer or contact id, is dropped by Frappe before the method runs.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `phone` | string | Required. A South African mobile number: 0, 27 or +27, then 6, 7 or 8, then eight digits. Spaces, dashes and brackets are allowed. Saved as `0821234567`. A number on another login is refused, because `User.mobile_no` is unique |
| `birthday` | string | `YYYY-MM-DD`, before today. Empty clears it |

Response: `{"status": "ok"}`. A refusal is `InvalidPhone` or `InvalidBirthday` (HTTP 417) with the message the screen shows under that field. Errors carry their type in `exc_type`.

```ts
// frontend/src/features/account/profile/ProfileView.vue
await updateProfile.submit({ phone, birthday });
```

### update_password

`portal.api.portal.update_password(old_password, new_password)`

Changes the logged-in person's password. POST. This session stays logged in, and every other session of the login is logged out. The code is `portal/services/password.py`.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `old_password` | string | Must be right. A wrong one counts as a failed login on Frappe's lock (System Settings **Allow Consecutive Login Attempts** and **Allow Login After Fail**) |
| `new_password` | string | Not empty, at most 512 characters, and passes the site's password policy (**Minimum Password Score**) |

Response: `{"status": "ok"}`. A refusal is `WrongPassword`, `TooManyTries` or `WeakPassword` (HTTP 417).

### upload_profile_picture

`portal.api.portal.upload_profile_picture()`

Stores a new photo for the logged-in person. POST, as `multipart/form-data` with the picture in the `file` part (frappe-ui's `FileUploader` sends this). It takes no name: it always works on the person's own `User`.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `file` | file | JPEG, PNG or WebP, judged by its content. At most **Evergro Portal Settings** > **Largest profile picture (MB)** |

The picture is turned upright, shrunk to at most 512 px a side and saved again without its camera details (such as the GPS location). It becomes a private `File` attached to the `User`, `User.user_image` points to it, and the old photo's `File` is deleted.

Response: `{"image": "<url>"}`, the same URL `get_profile` then returns. A refusal is `InvalidPicture` (HTTP 417).

## Other methods today

These exist but the screens do not use them yet. They return their own shapes, not the types, and later specs replace them.

| Method | What it returns today |
| :--- | :--- |
| `get_private_image(doctype, name)` | The private photo of the logged-in `User` (`doctype=User`, no name needed) or of one of the customer's `Address` records. Anything else is refused. `get_profile` adds `&v=` and a short hash of the file, so a new photo gets a new URL and the browser does not show the old one |
| `get_invoices()` | Submitted sales invoices, newest first |
| `get_payment_methods()` | Active saved cards. Planned to become `get_payment_method()`, one card ([spec 009](../../specs/009-payments.md)) |
| `set_default_payment_method(name)`, `remove_payment_method(name)` | Card changes. Planned for removal ([spec 009](../../specs/009-payments.md)) |

## Related pages

- [Doctypes and fields](doctypes.md)
- [How it works](../introduction/how-it-works.md)
