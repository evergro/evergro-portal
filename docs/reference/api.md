---
title: API methods
---
Every method the Vue app calls. Customer methods live in `portal.api.portal` and need a logged-in customer. The full planned list is the method map in [spec 003](../../specs/done/003-customer-api-and-security.md).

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

Response: a list of `CustomerAccount` (`id`, `name`, `isActive`, `isSignUpUnpaid`, `isByTransfer`) in `frontend/src/types/index.ts`. `isByTransfer` is true for a commercial customer group with no saved card, who pays by EFT.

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
| `openQuote` | The newest open, still valid Quotation of the customer (not one already turned into a Subscription) whose card this person has not closed: `{id, total, validTill}` (total without optional lines), else `null` |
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
| `paymentAlert` | `PaymentAlert` when a payment failed or an invoice is overdue and no money is on its way, else `null` (spec 073) |
| `firstName` | The `User`'s first name, as in `get_profile`. The greeting says "Hi" and this |
| `nextVisit` | The earliest `Upcoming` visit from today, as a `Visit`, or `null` |
| `lastVisit` | The latest `Completed` visit, as a `Visit`, or `null` |
| `notice` | A `Rescheduled` visit from 7 days before its date until its new visit's date has passed, or a `Skipped` visit until 2 days after its date, as a `Visit`, or `null`. With several, the soonest date |
| `checklist` | `HomeChecklist`: `account` (always true), `contact` (a `Customer Notification Setting` was saved, not merely opened), `accessNotes` (a property has `custom_access_notes`), `card` (an active `Paystack Customer Authorization`; only its existence is checked). `card` and `billingDay` are null for a customer who pays by EFT, and the step is not shown |
| `isNewMember` | The customer was made in the last 14 days and the checklist is not complete |
| `isOnHold` | Visits are held for an overdue invoice: the switch **Hold visits when an invoice is overdue** is on and the customer is tagged `Service Paused` |
| `cardPrompt` | `{hasBillingDay}` when Home should ask for a saved card: a running plan, not ending, that is collected from cards (the gateway has **Auto Charge Subscriptions** on and the customer group is not commercial), no active card, not locked at sign-up, and the setup guide not showing. Else `null` |

A `Visit` has `hold`: `active` while it is held, `passed` when its day went by during a hold, else `null`. A held visit has `canSkip` and `canReschedule` false, and `skip_visit` and `request_reschedule` refuse it.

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

### skip_visit

`portal.api.portal.skip_visit(visit_id)`

Skips an upcoming visit before it starts (spec 042). POST. Another customer's visit answers "Not found"; a visit past the skip cut-off answers a ValidationError. Returns the `Visit`.

### request_reschedule

`portal.api.portal.request_reschedule(visit_id, date, note=None)`

Asks to move a visit to one of its `rescheduleDates` (`date` as `YYYY-MM-DD`, `note` up to 500 characters). POST. Returns the `Visit`, whose `request.state` is `Reschedule requested`.

Every `Visit` carries `canSkip`, `canReschedule`, `rescheduleDates` (`{ isoDate, label }`) and `request` (`{ state, requestedDate, note, declineReason }` or `null`). Staff answer with `portal.api.staff.accept_reschedule(visit)` (returns the new visit) and `portal.api.staff.decline_reschedule(visit, reason)`, both POST and both needing write permission on the visit. `portal.api.staff.reschedule_visit(visit, date, reason)` (POST, staff only) is the Desk **Reschedule** button: it marks the visit `Rescheduled` and returns the new visit's name (spec 056).

A `Visit` also carries `progress` (`confirming`, `arrived` or `null`) and `isAhead` (spec 072). `confirming` is an `Upcoming` visit whose date has passed, or that was finished today and is not closed. `arrived` has an arrival time today and no finish. Dates are those of the site's time zone.

The Desk report **Visits to close** calls `portal.api.staff.close_visits(visits)` and `portal.api.staff.mark_visits_not_done(visits, reason)`. Both are POST, need write permission on `Service Visit` and return `{ "closed": [names], "left": [{ "visit", "reason" }] }`.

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

`PropertyPlan`: `id` is the subscription's plan row, so the same plan running twice gives two entries. `name` is the plan in the customer's words: a package plan is "{item name} Yard Maintenance - Weekly" or "- Biweekly" from the plan's visits a month ("Standard Yard Maintenance - Weekly", spec 060; a plan with another number of visits keeps "{item name} package"), an add-on is its item name without " - Monthly Add-On", both with ", paid yearly" for a yearly plan; any other plan keeps its `plan_name`. How often is never in `name`, it is in `frequency`. `frequency` is "Weekly" for 4 visits a month, "Every 2 weeks" for 2, "Monthly" for 1 and "N visits a month" otherwise, or `null` for an old plan saved without visits a month. `status` is the subscription's status: `Trialling`, `Active`, `Past Due Date` or `Unpaid`. What a visit costs is not sent: customers do not see a price per visit.

```ts
// frontend/src/data/useProperties.ts
const properties = useProperties();
```

### get_property

`portal.api.portal.get_property(property_id)`

Returns one property for **Property details**, the same `Property` as in the list. GET.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `property_id` | string | The `Address` name. An address that is not linked to the active customer, is disabled or does not exist gives `DoesNotExistError` ("Not found"), so ids cannot be guessed |

```ts
const property = useProperty(() => route.params.id);
```

`Property.offer` is **Your price** (spec 028): `null` while a plan runs on the property and in the list; else `{isVerified, packages, fortnightlyPackages, recommendationId, addOns, startDates, hasCard}`. An unverified drawing has `isVerified: false` and no packages. Prices come from `pricing.get_selling_rate` (Standard Selling, the item's stock unit, valid today).

### start_property_plan

`portal.api.portal.start_property_plan(property_id, package, frequency, add_ons, start_date)`

Starts the chosen package on one of the customer's verified properties with no running plan, and returns the `Property` with its plan. POST. The price is worked out again on the server. Someone else's property gives `DoesNotExistError`; no active card with `recurring_consent` gives `NoSavedCard` (the screen opens **Active card** with `?return=`); a day that is not one of `offer.startDates`, a once-off add-on, an unverified drawing or a second start is refused.

### Desk methods for staff (spec 028)

In `portal.api.staff`, for Sales User, Sales Manager and System Manager; each also checks the record's own permission. `get_property_prices(address, frequency)` (GET), `make_customer_from_lead(address)` (POST), `make_quotation(address, package, frequency, add_ons)` (POST, returns the Draft Quotation), `get_start_dates(quotation)` (GET), `start_subscription(quotation, start_date)` (POST, also needs Subscription create, returns `{subscription, onceOff}`) and `get_quote_link(quotation)` (POST, returns the customer's `/quote/<name>?key=` link of a submitted quote; a draft or cancelled quote is refused). See [Quote from a verified property](../guides/quote-from-a-verified-property.md).

### get_map_config

`portal.api.portal.get_map_config()`

Returns `{apiKey}`, the Google Maps browser key from the site config `google_maps_api_key`. GET. Fails with a plain message when the key is not set.

### get_zone_map

`portal.api.portal.get_zone_map()`

Returns everything the [Map view of Route Zone](../guides/see-the-zone-map.md) draws. GET. For **Sales User**, **Sales Manager** and **System Manager** with read on **Route Zone**; anyone else gets `PermissionError` (HTTP 403).

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | |

Response: `ZoneMapData` in `frontend/src/services/measure/overview.ts`.

| Key | Each row |
| :--- | :--- |
| `zones` | `name`, `weekday`, `crew`, `is_active`, `boundary` (`[{lat, lng}]`, empty when not drawn), `property_count` (by **Route zone**), `waiting_count` (pins inside the boundary). Inactive zones are included |
| `properties` | One for each enabled customer `Address` with a pin: `address`, `address_line`, `lat`, `lng`, `customer`, `customer_name`, `zone`, `subscription` (the oldest running one, or `null`) |
| `waiting` | One for each pinned `Address` of a waitlisted `Lead` that is not also a customer's: `address`, `address_line`, `lat`, `lng`, `lead`, `lead_name` |

```js
const { message } = await frappe.call({ method: "portal.api.portal.get_zone_map", type: "GET" });
```

### set_property_location

`portal.api.portal.set_property_location(property_id, latitude, longitude, shapes)`

Saves the pin and the grass and paving shapes of one property and returns the `Property`. POST. The server works out `lawnArea` (all grass) and `pavingArea` (all paving) from the shapes with the same formula as Google's `computeArea`, and `areaBand` follows the grass. It never takes an area from the browser.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `property_id` | string | Checked like `get_property` |
| `latitude`, `longitude` | number | The pin. Off the map is refused with `InvalidLocation` (HTTP 417) |
| `shapes` | `MeasureShape[]` | 1 to 50 shapes, each `{type: "grass" \| "paving", path: [{lat, lng}]}` with 3 to 200 points. Anything else, or more than **Largest lawn** in `Evergro Portal Settings` of grass or of paving, is refused with `InvalidShapes` (HTTP 417) |

When staff ticked **Verified by staff** on the Address, the save is refused with `PermissionError` (HTTP 403) and the message "Verified by Evergro. Contact us to change it." Nothing is saved on any refusal.

```ts
await useSetPropertyLocation().submit({ property_id, latitude, longitude, shapes });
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

Saves the logged-in person's phone and birthday on their `User`. POST. Used by **Your profile** through `useUpdateProfile`. The name and email cannot be changed here. Any other argument, such as a customer or contact id, is dropped by Frappe before the method runs.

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

### get_payment_method

`portal.api.portal.get_payment_method()`

Returns the customer's one active card for **Account > Payments > Active card**, or `null`. GET.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The customer comes from the session |

Response: `PaymentCard` in `frontend/src/types/index.ts`, or `null`. With several active cards it returns the one marked `custom_default`, else the newest. `type` is the brand (`Visa`, `Mastercard`, or the brand Paystack sent, like `Verve`). `expiry` is `MM/YY`. `cardholder` is always empty, because Paystack does not send the name on the card. The `authorization_code` is never read or returned.

```ts
// frontend/src/data/usePayments.ts
const card = usePaymentMethod();
```

### get_billing_day

`portal.api.portal.get_billing_day()`

Returns the customer’s billing date and whether they may change it now, for **Account > Payments > Billing date**. GET.

Response: `BillingDay` in `frontend/src/types/index.ts`: `day` (1 to 28, `31` for the last day of the month, or `null` when none is set), `canChange`, `reason` (the plain-English sentence when `canChange` is false) and `nextChangeOn` (the date the customer may change it again, or `null`). The customer comes from the session.

### update_billing_day

`portal.api.portal.update_billing_day(day)`

Saves the customer’s billing date. POST.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `day` | int | 1 to 31. The 29th, 30th and 31st all mean the last day of the month and are stored as 31 |

The server checks every limit again: a day outside 1 to 31, no saved card, an overdue invoice, or a change inside **Billing day change interval (days)** is refused with `ValidationError` and the reason as its message. On success it sets `Customer.custom_billing_day` and `custom_billing_day_changed_on` (today) and returns the new `BillingDay`. Invoices already raised keep their due date.

### get_transactions

`portal.api.portal.get_transactions()`

Returns the customer's invoices and payments for **Transactions**, newest first. GET.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The customer comes from the session |

Response: a list of `Transaction`. Invoices are submitted `Sales Invoice` rows, without credit notes: `amount` is `grand_total`, `status` is `Paid` (nothing outstanding), `Overdue` (past `due_date`) or `Due`. Payments are submitted `Payment Entry` rows of type Receive for the customer, always `Paid`, with `paid_amount`.

### download_invoice

`portal.api.portal.download_invoice(invoice)`

Sends one invoice as a PDF file named `<invoice>.pdf`. GET, as a plain link, so the browser downloads it with the session cookie.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `invoice` | string | A submitted `Sales Invoice` of the active customer, or the name of one that was cancelled and amended: the PDF is the newest amendment (spec 053). Someone else's, a draft or a cancelled one with no amendment gives `DoesNotExistError` (HTTP 404). Both the name given and the newest one must be the customer's |

The PDF uses the **Sales Invoice** default print format, else Frappe's standard one.

```ts
// frontend/src/data/usePayments.ts
const url = getInvoiceDownloadUrl("ACC-SINV-2026-00033");
```

### start_invoice_payment

`portal.api.portal.start_invoice_payment(invoice)`

Returns the checkout page for the whole outstanding amount of one invoice. POST. **Pay current invoice** and **Pay now** use it, and the portal shows the page in a frame.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `invoice` | string | Checked like `download_invoice`: an old name opens the checkout of the newest amendment, so `?invoice=ACC-SINV-2026-00262` pays `ACC-SINV-2026-00262-1` with its late fee. A paid invoice gives `InvoiceAlreadyPaid` (HTTP 417) |

Response: `{"url": "/paystack-checkout/<payment log>", "invoice": "<the invoice being paid>"}`. `invoice` is the newest amendment, so it differs from the argument when the invoice was amended. A second call reuses the open link, so a double tap makes one Payment Request. ERPNext only lets staff create a Payment Request, so after the ownership check `frappe_paystack.api.make_payment_link_for_owner` makes it as Administrator.

### restart_sign_up

`portal.api.portal.restart_sign_up()`

Makes a new plan from a sign-up that was cancelled because it was not paid (spec 064). POST, no arguments, the customer comes from the session. Refused when there is no cancelled sign-up. `get_finish_sign_up` returns `isCancelled` for it, and `start_card_update` refuses until the restart.

### start_card_update

`portal.api.portal.start_card_update()`

Returns the card check that proves and saves a new card. POST. **Active card** > **Update card** uses it and shows the page in a frame.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The customer comes from the session |

Response: `{"url": "/paystack-checkout/<payment log>", "amount": 1.0}`. The amount is **Card check amount** in `Evergro Portal Settings`. An open card check for the same amount is reused. The log is linked to the `Customer` (no invoice) and always saves the card. When it is paid, `frappe_paystack` books an unallocated advance `Payment Entry`, and `portal.services.payments.keep_one_card` (on update of `Paystack Customer Authorization`) makes the new card the default and switches the others off.

### The checkout page (frappe_paystack)

The page is `frappe_paystack`'s `/paystack-checkout/<reference>`. With `?embed=1` it has no website navbar or footer, and it posts messages to the portal with `postMessage`, same origin only: `{source: "paystack-checkout", type: "height", height}`, `{type: "overlay", open}` while Paystack's window is open (the portal then makes the frame fill the screen) and `{type: "result", status: "paid", reference}`. `useCheckoutFrame` in `frontend/src/features/account/payments/` listens.

When the logged-in user is a contact of the invoice's customer (ERPNext's `get_parents_for_user`), the page data also has `is_owner`, `owner_email`, `billing_address_parts` and `saved_cards` (`name`, `brand`, `last4`, `expiry`, never the code). A guest with the link gets none of them. Two methods are only for that owner:

| Method | What it does |
| :--- | :--- |
| `frappe_paystack.api.pay_with_saved_card(reference, authorization)` | POST. Charges the owner's saved card for the link on the server, with no Paystack window. Refuses a guest, another customer's user or card, a paid invoice, and a second charge while the first waits for Paystack's webhook. A decline gives "The saved card was declined: …" |
| `frappe_paystack.api.start_payment_attempt(reference)` | POST, guest. Called before Paystack's window opens. Asks Paystack about the link's last reference: paid is booked as the webhook would and returns `{"paid": 1}`; failed or abandoned returns the next reference (`name-2`, `name-3`); still processing is refused. The log name stays in `metadata.reference` |
| `frappe_paystack.api.confirm_payment_attempt(reference)` | POST, guest. Called when Paystack reports success. Books the payment at once if Paystack confirms it, so a saved card or a paid invoice does not wait for the webhook. Never books twice |
| `frappe_paystack.api.update_payer_details(reference, email, mobile, address_line1, city, pincode)` | POST. Saves the email and mobile on the customer's primary `Contact` (and its copy on `Customer`) and the billing `Address`. An address that is also the preferred shipping address gets a new billing address instead. Refuses a bad email or an empty street or city with `InvalidPayerDetails` |

### get_notification_settings

`portal.api.portal.get_notification_settings(channel)`

Returns the five switches for one channel. GET. `channel` is `email` or `whatsapp` (any case). It reads the stored record and never writes; with no record it answers the defaults, as the senders do (spec 041). An unknown channel gives a validation error.

Response: `NotificationSettings` in `frontend/src/types/index.ts`: `reminders`, `completed`, `invoices`, `promotions`, `referrals`, each a boolean.

### save_notification_settings

`portal.api.portal.save_notification_settings(channel, settings)`

Saves switches for one channel and returns all five. POST. `settings` is an object with any of the five keys, each `true` or `false`. An unknown key or a value that is not a boolean is refused and nothing is saved.

### get_notifications

`portal.api.portal.get_notifications()`

Returns the session user's own notifications, newest first, at most 50, and the unread count. GET. Only the portal's own Notification Types are listed, never another Frappe alert.

Response: `NotificationList` in `frontend/src/types/index.ts`: `unread` and `items`, each a `CustomerNotification` (`id`, `kind` such as `visit_tomorrow`, `title`, `body`, `link`, `isRead`, `createdAt` with the site's time zone).

A row that names an invoice, an order or a quote that was cancelled and amended is resolved when the list is read (`portal.services.notification_versions`, spec 053): its `link` opens the newest version, and an invoice-issued, late-fee, payment-failed or Pre-pay lapsed row says that version's name and amount. The stored row is not rewritten.

### mark_notification_read

`portal.api.portal.mark_notification_read(notification_id)`

Marks one of the session user's notifications read and returns `{unread}`. POST. Another user's id is refused with a permission error, as if it did not exist.

### mark_all_notifications_read

`portal.api.portal.mark_all_notifications_read()`

Marks all the session user's portal notifications read. POST. Returns `{unread: 0}`.

### get_push_status

`portal.api.portal.get_push_status(endpoint=None)`

Returns `PushStatus`: `publicKey` (the VAPID public key the browser subscribes with, public by design; made on first use when missing) and `isSubscribed` (this browser's `endpoint` is saved for the session user). GET. The private key is never returned.

### save_push_subscription

`portal.api.portal.save_push_subscription(subscription)`

Saves this browser (`PushSubscription.toJSON()`: an https `endpoint` and `keys.p256dh`, `keys.auth`) for the session user, and the first time also the customer's **Push** settings with the defaults. POST. A subscription without them is refused.

### delete_push_subscription

`portal.api.portal.delete_push_subscription(endpoint)`

Removes this browser. POST. Another user's browser is refused.

### get_support

`portal.api.portal.get_support()`

Returns the office phone and WhatsApp numbers for the **Support** tab. GET. The caller must be a customer.

Response: `Support` in `frontend/src/types/index.ts`: `phone` (the default company's `phone_no`) and `whatsapp` (`custom_whatsapp`, digits with the country code). Either is `""` when staff have not filled it.

### get_referral

`portal.api.portal.get_referral()`

Returns the session customer's referral code, link, discount and friends. POST, because the first call saves the code and Frappe keeps a change only on a POST (a GET made a new code on every refresh). The link is `<site URL>/refer/<code>`.

Response: `ReferralSummary` in `frontend/src/types/index.ts`: `code`, `url`, `percentPerFriend`, `maxPercent`, `currentPercent` and `referrals`, each `{name, month, status, percent}`. `status` is `Pending`, `Active`, `Paused` or `Ended`, worked out on each call. `percent` is what that friend adds, 0 unless `Active`.

### get_offer (guest)

`portal.api.promo.get_offer(slug, ref=None)`

The offer page of a Campaign (spec 024). GET, open to guests, limited to 30 calls a minute for each IP address. Response: `Offer` in `frontend/src/types/index.ts`. `ref` is a referral code from the link a customer shared (spec 032): a customer's code gives their first name as `invitedBy`, any other code gives `null` and no error, so a code cannot be probed for more than a first name. The `/refer/<code>` page redirects (302) to `/offer/<referral offer>?ref=<code>`: the running Campaign of type **Referral discount** for new clients with the latest start date, else `/offer/standard?ref=<code>`.

### get_public_support (guest)

`portal.api.promo.get_public_support()`

The same two numbers for guests on the promo pages. GET, open to guests because the pages are public, limited to 30 calls a minute for each IP address. It returns only `phone` and `whatsapp`.

### get_offer_quote (guest)

`portal.api.promo.get_offer_quote(slug, answers, shapes, latitude, longitude, frequency=None)`

The price page of an offer (specs 025, 026, 060). POST, open to guests, limited like the offer's other prices. The server works the areas out from the shapes. `frequency` is `Weekly` or `Fortnightly` (the Biweekly switch on the page; the stored word stays Fortnightly) and wins over what the answers implied; anything else is refused. Response: `packages` (`OfferPackage`: `id`, `name` is the full "Standard Yard Maintenance - Weekly", `label` is "Standard", `includes` is the whole package from its Product Bundle in catalogue order, `perMonth`), `recommendation`, `addOns` (the retired weed control and hedge trim are never listed; `description` is the Item's description cut to two plain sentences, empty when it only repeats the name), `deals`, `frequency`, `upsells` and `outcome`. Standard's price is the Essential month plus **Standard price, %** of the gap up to Premium, for the frequency asked (spec 060).

### get_open_days (guest)

`portal.api.promo.get_open_days(slug, latitude, longitude)`

The first visit days a visitor may choose on the details step of an offer (spec 029). POST, open to guests, limited to 30 calls a minute for each IP address. It returns five `OpenDay` rows, `{date, weekday}`: the pin's Route Zone's next open day at least `first_visit_lead_days` from today, then the four after it. A pin outside every zone, or an offer that has ended, gets an error.

### start_subscription (guest)

`portal.api.promo.start_subscription(slug, details, selection)`

Signs a visitor up from an offer (spec 029). POST, open to guests because the offer is public, limited to 3 calls in 5 minutes for each IP address. `details` holds `name`, `phone`, `email`, `address`, `suburb`, `city`, `postal_code`, `consent`, `password` and an optional `birthday`; `selection` holds `answers`, `shapes`, `pin`, `package`, `frequency`, `add_ons`, `terms_version`, `start_date` (one of `get_open_days`, else the first), `payment` (`service_day`, the default, `month` or `year`, spec 043) and an optional `ref`, the referral code of the link the visitor opened. The server works the price out again from the shapes, then makes in one transaction the CRM Lead (or reuses it) with its notes, the Address, the Customer, the Contact, the User (Website User, role Customer, the visitor's password, no welcome email), the Portal User row, the Subscription, the billing day, the terms comment and, with a customer's `ref`, a **Customer Referral** that is Signed up at once (spec 032). For `month` and `year` it then runs ERPNext's own subscription run for the first visit day, which makes the first invoice now (a `year` subscription is on the yearly plans). Any error undoes all of it. Only then it logs the new user in.

Response: `OfferSignUp` in `frontend/src/types/index.ts`: `redirect` (the card page, `/portal/account/payments/card?first=1`, or for `month` and `year` the checkout, `/portal/account/payments/checkout?invoice=<invoice>&first=1`), `firstVisit`, `packageName`, `frequency`, `perMonth`, `onceOff`, `onceOffTotal`, `payment`, `invoice` (null for the service day) and `amountNow` (the card check, or the invoice's outstanding amount). A known email, a phone on a customer's contact, a lead already converted, or the referrer's own email or phone with their own `ref` all get one message: "We could not create an account with this email. If you already have one, please log in." A weak password, a pin outside the zones, a size we quote by hand, an add-on with no price or a day that is not open are refused with a plain message. A logged-in person is refused.

### get_payment_choices (guest)

`portal.api.promo.get_payment_choices(slug, selection)`

The amounts of **How do you want to pay?** on Start your plan (spec 043). POST, open to guests like the offer's prices, 30 calls a minute. `selection` is the sign-up's. The server makes the same lines as sign-up from the areas of the shapes, applies the offer's first-invoice discounts and the yearly discount as the invoice hooks do, and rounds as the invoice rounds. Response: `PaymentChoices`: `perMonth`, `firstCutFree` (the free first cut in rand when it is the offer's only first-month discount, else 0; spec 048), `yearWorking` (`months`, `perMonth`, `total`, `annualDiscount`, `offerDiscount`, `isFreeCut`, `rounding`, `amount`: the year's invoice worked out line by line, 10% off all twelve months, then the first month's offer in full), `onceOffTotal`, `annualPercent` and `choices`, each `{id, amountNow, saving}` for `service_day`, `month` and `year` (`saving` is what twelve monthly invoices would cost less the year). Sign-up works everything out again; the browser never sends an amount.

### get_shared_quote (guest)

`portal.api.promo.get_shared_quote(name, key)`

The quote link page (spec 035). GET, open to guests because the Document Share Key in the link is the proof, limited to 30 calls a minute for each IP address. A wrong, missing or expired key, or a quote that is not submitted, gets the one error "This link is not valid." (404). One exception: an expired key still works while the quote's unpaid Pre-pay order has lost its discount and the full price is unpaid; the quote is accepted, so only paying is left. Response: `SharedQuote` in `frontend/src/types/index.ts`: `name`, `date`, `validTill`, `customerName`, `acceptName` (fills **Your name**: the quote's contact, else the customer's name; for `get_quote` the logged-in person's name), `property`, `kind` (`plan` or `once`), `lines` (`id`, `name`, `description`, `qty`, `amount`, `isOptional`, `frequency`; once the quote is not `open`, extras that were not added are left out and the added ones have `isOptional: false`), `total` (the lines that are not optional), `currency`, `terms` (cleaned HTML), `termsVersion`, `status` (`open`, `accepted`, `declined` or `closed`), `canReopen`, `depositUrl` (an accepted quote's unpaid checkout, else `null`), `lapsedBalance` (the full price still unpaid after the Pre-pay discount lapsed, else `null`; `depositUrl` is then `null`), `pdfUrl` (`null` when the discount lapsed and the quote has expired), `depositPercent`, `prepayPercent`, `prepayMinimum` and `prepayUnpaidDays` (0 never).

Each line of `lines` carries `beforeAfter` (spec 055): `{before, after, caption}` from the Item's before and after photos, or `null` when the item has no pair or its photos are private files. `portal.services.before_after.get_before_after(item_code)` is the one reader. Only this payload and the portal's `get_quote` carry it.

### accept_shared_quote (guest)

`portal.api.promo.accept_shared_quote(name, key, accepted_by, optional_lines, terms_version, payment='deposit')`

Accepts the quote (spec 035). POST, open to guests with the key, limited to 5 calls in 5 minutes for each IP address. `optional_lines` is a JSON list of the ticked optional line ids; `terms_version` must match the terms shown. A quote with a package line starts the subscription and sends the portal invite: `{next: "invite", startDate, isInvited}`. Any other quote becomes a submitted Sales Order without the unticked lines and answers `{next: "deposit", deposit, url}` with the frappe_paystack checkout path (or `next: "done"` when the deposit percent is 0). With `payment='prepay'` the order gets the Pre-pay discount and `deposit` is the whole amount; refused at or below the minimum. That order also gets `custom_prepay_accepted_on`; left completely unpaid for `prepay_unpaid_days`, a daily job amends it without the discount (spec 050). A Comment on the quote records the name, time, ticked lines and terms version. An accepted or closed quote, an unknown line, a blank name or changed terms are refused.

### pay_shared_quote (guest)

`portal.api.promo.pay_shared_quote(name, key)`

Pays what is left after the Pre-pay discount lapsed (spec 050). POST, 10 calls in 5 minutes for each IP address. Answers `{url}`, the frappe_paystack checkout path for the whole outstanding amount of the amended Sales Order. An open link is reused; an expired one is replaced. Refused ("There is nothing left to pay on this quote.") for any other quote.

### decline_shared_quote, reopen_shared_quote (guest)

`portal.api.promo.decline_shared_quote(name, key, reason, note=None)` and `reopen_shared_quote(name, key)`

POST, 10 calls in 5 minutes for each IP address. `reason` is a **Quotation Lost Reason** of the page: Too expensive, Found someone else, Not needed now, Wrong scope, Something else. Reopen works only while the quote is declined and still valid. Both answer the `SharedQuote`.

### get_quote, accept_quote, pay_quote, decline_quote, reopen_quote, dismiss_quote_card

`portal.api.portal.*(name, …)`

The same page inside the portal, with the same arguments and answers without `key`. The quote must be submitted and addressed to the session's customer, else a permission error. `dismiss_quote_card(name)` hides the Home card of that quote for this person.

### get_google_rating (guest)

`portal.api.promo.get_google_rating()`

Evergro's Google rating (spec 039). GET, open to guests, limited to 30 calls a minute for each IP address. It reads the Redis cache only and never calls Google. Response: `GoogleRating` (`rating`, `count`, `url`, `reviews` with `author`, `photo`, `rating`, `text`, `when`) or `null` when the cache is empty.

### get_member_offer

`portal.api.portal.get_member_offer()`

Returns the first running offer for existing clients that this person has not answered, or `null`. GET. `null` while the getting started guide shows, or without promotions on. Response: `MemberOffer`.

### get_member_offer_preview

`portal.api.portal.get_member_offer_preview(campaign, property_id)`

What accepting would do to one property: price a month before and after, once-off lines, the amount due now and the days to choose from. GET. The property must be the customer's. Response: `MemberOfferPreview`.

### respond_to_member_offer

`portal.api.portal.respond_to_member_offer(campaign, action, property_id=None, day=None)`

Answers the offer. POST. Only the offer the customer is being shown is accepted.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| `campaign` | string | The offer's id |
| `action` | string | `accepted` or `dismissed` |
| `property_id` | string | Needed when there is more than one property with a plan |
| `day` | string | `YYYY-MM-DD`, one of the preview's `startDates`. Needed for a once-off deal |

Returns `null` when dismissed or left for the office, else the preview with `invoice`: the invoice to pay now, or `null`.

## Rollout (staff)

Both methods need the `System Manager` role and take `customers` as a JSON list of customer names.

### invite_customers

`portal.api.rollout.invite_customers(customers, resend=0)`

POST. Gives each customer a login and one invite email. Returns a list of `{customer, outcome, message?}` in the order given. `outcome` is `Invited`, `Invite sent again`, `Linked to an existing login`, `Already invited`, `Already active`, `No email`, `Not found` or `Failed` (with `message`). One failure does not stop the others.

### get_rollout_status

`portal.api.rollout.get_rollout_status(customers)`

GET. The rows of the Portal Rollout report for those customers: `customer`, `customer_name`, `mobile_no`, `email`, `is_subscriber`, `upcoming_visits`, `next_visit`, `has_card`, `status`. It never returns the card code.

## Maps in Desk (staff)

Both need the `Sales User`, `Sales Manager` or `System Manager` role; a customer or a guest gets a permission error.

### get_desk_map_key

`portal.api.portal.get_desk_map_key()`

GET. The Google Maps browser key for the Address and Route Zone maps.

### get_route_zone_outlines

`portal.api.portal.get_route_zone_outlines()`

GET. Every active Route Zone with a boundary, by name: a list of `{name, weekday, boundary}`, where `boundary` is the list of `{lat, lng}` corners. The Route Zone map draws them faint under the zone being edited (spec 030).

```js
frappe.call({ method: "portal.api.portal.get_route_zone_outlines", type: "GET" })
```

## Plan: pause and upgrade

In `portal.api.plan`. The customer comes from the session, and every `subscription` name is checked against it: another customer's plan gives `DoesNotExistError` (HTTP 404). A guest is refused. There is no cancel and no change-plan method (spec 065).

### get_plans (GET)

The customer's running plans, one card each: `{id, propertyId, property, perMonth, isEnding, endsOnText, pause, pendingChangeText, canUpgrade}`. `canUpgrade` is true for a yard maintenance plan that is running, not ending, not paused, has no change waiting, has a checked lawn drawing and is not on the top plan.

### get_pause_options (GET), pause_plan, confirm_resume, cancel_pause, resume_pause_early (POST)

Pause for 1 to 3 months from the end of the paid month, confirm the restart date, take back a pause that has not started, end a running pause at the first day not yet billed. The visit generator and `skip_visits_in_pause` both read `plan_pause.is_paused_on`.

### get_upgrade_link (POST)

`subscription` in. Returns `{quotation, url}`, where `url` is `/quote/<name>?key=<key>` of a submitted quote that offers only the plans costing more a month than today's package. A second call returns the same open quote. A plan that cannot upgrade gives `UpgradeNotAllowed` with the reason in words.

## Other methods today

These exist but the screens do not use them yet. They return their own shapes, not the types, and later specs replace them.

| Method | What it returns today |
| :--- | :--- |
| `get_private_image(doctype, name)` | The private photo of the logged-in `User` (`doctype=User`, no name needed) or of one of the customer's `Address` records. Anything else is refused. `get_profile` adds `&v=` and a short hash of the file, so a new photo gets a new URL and the browser does not show the old one |

## Related pages

- [Doctypes and fields](doctypes.md)
- [How it works](../introduction/how-it-works.md)
