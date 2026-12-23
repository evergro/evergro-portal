---
title: Doctypes and fields
---
The records the portal reads and the fields it adds to standard doctypes. The full list, including planned doctypes and the reason for each, is [`specs/data-model.md`](../../specs/data-model.md).

## Standard doctypes it reads today

| Doctype | Used for |
| :--- | :--- |
| `User` | The person: login, name, mobile number, birthday and photo. Customers are `Website User` accounts |
| `Customer` | The customer and their "customer since" date |
| `Contact` | Not used for the profile. A patch copies its mobile number, birthday and photo into blank `User` fields |
| `Address` | The customer's properties, through the standard **Links** rows to the `Customer`. See [Set up a property](../guides/set-up-a-property.md) |
| `Sales Invoice` | Billing history |
| `Paystack Customer Authorization` | The saved card, from `frappe_paystack` |
| `Subscription`, `Subscription Plan`, `Item`, `Company`, `Employee` | What a visit is budgeted from, and the crew. `Subscription` is overridden (`portal/overrides/subscription.py`) to fix **Cancel Subscription** on ERPNext v15 (it skips the visits after the paid month, or every upcoming visit when you tick **Skip all upcoming visits now**; spec 067) and to check that its **Service Address** is the customer's |

## Doctypes this app owns

### Service Visit

One trip to a customer's property. Shared with the planned crew app (`evergro_field`), which must use this doctype, not make its own. After install and migrate, `portal/install.py` checks that every field the portal reads is still there and stops with an error that names a missing one. Named `SV-YYYY-#####` by the controller, so a deleted visit's number is never given to a new one: Frappe cleans up a deleted record's notifications and ToDos later, in a worker, by name. How staff use it: [Add a service visit](../guides/add-a-service-visit.md).

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| `customer`, `address` | The customer and the property | Required |
| `subscription`, `service` | What the customer buys | `service` comes from the plan when blank: the package, else the one item that is not in **Offer Add-ons**. The subscription must be the customer's |
| `scheduled_date`, `window_start`, `window_end` | When the visit is planned | The window end must be after its start. A new visit with no time copies its Route Zone's window (spec 072) |
| `status` | `Upcoming`, `Completed`, `Skipped`, `Rescheduled` | A customer's cancellation is `Skipped` |
| `reason` | Why it was skipped or moved | Required for `Skipped` and `Rescheduled` |
| `rescheduled_to` | The new visit | Required for `Rescheduled`, same customer |
| `scheduled_date` | The day of the visit | Fixed once saved (spec 056). Move a visit with **Reschedule** |
| `tasks` | What the crew does | Copied from the `custom_visit_tasks` of the items on the subscription's plan when the visit is made (spec 056) |
| `customer_request` | `Skipped by customer`, `Reschedule requested`, `Reschedule accepted`, `Reschedule declined` | Set by the portal and the Desk buttons (spec 042). Read only |
| `requested_date`, `request_note`, `decline_reason` | The day and note the customer asked for, and staff's reason for a decline | Read only. The customer sees the decline reason |
| `arrival_time`, `finish_time` | When the team was on site | Finish after arrival. Blank stays blank (Frappe would fill the time of saving) |
| `summary`, `notes`, `team_note`, `tasks` | What was done | Shown to the customer |
| `before_photo`, `after_photo` | Photos | Private files |
| `crew` | `Service Visit Crew Member` rows: `employee`, `allocated_hours`, `actual_hours` | One row per employee |
| `visit_revenue`, `target_rate`, `budgeted_hours` | The budget | Read only. Copied when the visit is new or its subscription or service changes |
| `actual_man_hours`, `hours_variance`, `revenue_per_man_hour` | How it went | Read only. Never shown to the customer |

While [visits are held](../guides/hold-visits-when-overdue.md), the permission query also leaves a held customer's Upcoming visits of today and later out of every staff list.

Permissions: System Manager has full access. `Dispatcher` can read and write, not create or delete (spec 072). The `Customer` role can read, and the hooks in `portal/permissions.py` narrow that to the customer's own visits, so Frappe serves a visit's private photos only to its customer and staff.

### Dispatcher role

The office person who owns the visits ([Close the day's visits](../guides/close-the-days-visits.md)). A fixture. Read and write on `Service Visit`, read on `Route Zone`. `portal/services/dispatcher.py` adds, after a migrate, read on `Customer` and `Address` and select on `Employee` and `Item`. Frappe then keeps its own copy of the permissions of those four doctypes, as the Role Permissions Manager does.

`Route Zone` holds `default_window_start` and `default_window_end` (Time): both or neither, the end after the start. New zones start with 08:00 to 12:00.

### Evergro Portal Settings

Settings for the portal, in Desk at `/app/evergro-portal-settings`. One record (a single). Only System Manager can open it. Named so because Frappe already has a `Portal Settings`. Spec 010 adds the referral fields.

| Field | What it holds | Notes |
| :--- | :--- | :--- |
| `max_profile_picture_mb` | The largest profile picture a customer may upload, in MB | 5 until someone saves another value. Frappe's own **Max File Size** (25 MB) is too big for a photo |
| `max_access_notes_length` | The most characters in a property's access notes | 500 until someone saves another value |
| `max_lawn_area` | The largest lawn a customer may draw, in m² | 5000 (spec 019) |
| `referral_percent_per_friend`, `referral_percent_cap`, `referral_item_group` | The discount for each active friend (10), the most discount (100) and the Item Group of the standard visit items | A migrate sets the group to **Maintenance Services** when it is empty (spec 032). The lawn slices, paving and green waste sit there; beds, GreenCare and add-ons do not, so they are never discounted. The discount uses the rate the invoice bills, so a plan priced from the price list counts. With an empty group no referral discount is applied (spec 010) |
| `standard_price_position_percent` | How far from the Essential month to the Premium month Standard costs, for the same property and frequency (spec 060). Between 1 and 99; 50 is the midpoint | 70 (owner, 2026-12-23; was 65). It changes new offers and quotes only |
| `winter_starts_on`, `winter_ends_on` | The winter of plans ticked **Every two weeks in winter** (spec 076) | 1 June and 21 September. Only the day and month count |
| `clean_up_percent_of_premium` | The once-off clean-up's price as a share of the property's weekly Premium month (4 visits and GreenCare for its lawn), in whole rand | 75 (owner, 2026-12-04; spec 045). 0 uses the clean-up's Item Price. A quote without a drawing always uses the Item Price |

### Lawn Area Band

A range of lawn sizes in m², with the Subscription Plan to sell for each frequency. `band_label` (the name), `from_area` (included), `to_area` (excluded) and a table `plans` of `frequency` (`Weekly` or `Fortnightly`) and `plan` (Subscription Plan). The plan's cost is the price, so a band with no plan row has no price yet. Bands may not overlap or leave a gap between the smallest and the largest band (the error names the gap), and a band that would open a gap cannot be deleted. Areas outside all bands are quoted by hand. An Address's `custom_area_band` is the band its `custom_lawn_area` falls in, set when the Address is saved (spec 019).

### Customer Referral

One friend a customer referred: `referrer`, `referred_name`, `referred_customer` (a friend can be referred once), `lead` (read only, the Lead the friend made on the referral page; the old `crm_lead` text field stays, hidden) and `status` (`Pending` or `Signed up`, set from `referred_customer`). The friend's current state and the discount are worked out, not stored (spec 010).

### Customer Notification Setting

Which messages a customer wants on one channel. One record for each customer and channel, named `<customer>-<channel>`. The Email and WhatsApp records are made with the defaults when the Customer is made (a patch made them for older customers), so the screen shows what is stored and **Save changes** stays greyed until a switch changes (spec 041). Push has no record until a device allows it. Fields: `customer`, `channel` (`Email`, `WhatsApp` or `Push`) and five switches, `reminders`, `completed`, `invoices` and `referrals` (on by default) and `promotions` (off). A second record for the same pair is refused. Senders ask `portal.services.notifications.is_message_allowed`. How customers use it: [Choose which messages you get](../guides/choose-your-notifications.md).

### Web Push Subscription

One browser that allows the portal's push notifications (spec 044): `user`, `endpoint`, `p256dh`, `auth` and `user_agent` (the browser), named by a hash of the endpoint so one browser is one record. Made and removed by the customer's **Push notifications on this device** switch; a browser the push service no longer knows (404 or 410) is deleted at the next push. Only System Manager can open it in Desk. The keys it is sent with are `vapid_public_key` and `vapid_private_key` (a Password field) in **Evergro Portal Settings** > **Push notifications**, made once by the patch `make_vapid_keys`. How customers use it: [See your notifications](../guides/see-your-notifications.md).

## Photos stay in step

A photo added to a `User` (`user_image`), `Contact`, `Customer` or `Lead` (`image`) fills every linked record that has no photo yet. A photo that is already there is never replaced, and removing one spreads nothing. The links are the Contact's `user`, the Customer's **Portal Users**, the Contact's links to a Customer or Lead, and the Customer's `lead_name`.

A person's photo never goes to a `Company` customer or through one to a colleague. A photo added to a `Company` customer (its logo) fills only that company's own people and lead that have no photo. A private photo gets its own `File` row on each record it reaches, so Frappe serves it there. The code is `portal/services/photo_sync.py`, run on save through `doc_events` in `hooks.py` (spec 015).

## Custom fields today

| Doctype | Field | Type | Why |
| :--- | :--- | :--- | :--- |
| `Paystack Customer Authorization` | `custom_default` | Check | Marks the one active card |
| `Item` | `custom_target_hourly_rate` | Currency | Revenue each man-hour should earn on this service |
| `Company` | `custom_default_target_hourly_rate` | Currency | The same for services without their own rate |
| `Company` | `custom_google_review_url` | Data (URL) | Where **Rate us** sends a customer after a completed visit |
| `Subscription Plan` | `custom_visits_per_month` | Int, required, at least 1 | Visits one unit of the plan gives each month: the visit budget and the frequency customers see. Checked on save (`validate_visits_per_month` in `visit_budget.py`), because Frappe's required check lets 0 through |
| `Address` | `image` | Attach Image | The property photo. It was on the site before the `custom_` naming rule, so it keeps its name |
| `Address` | `custom_access_notes` | Small Text | Gate codes, pets, parking. The customer edits it, the crew reads it |
| `Address` | `custom_latitude`, `custom_longitude` | Float | The map pin of the property |
| `Address` | `custom_lawn_area` | Float | All the grass drawn, in m². Worked out from the shapes on save when there are shapes; staff may type it when nothing is drawn |
| `Address` | `custom_paving_area` | Float, read only | All the paving drawn, in m², for weed control priced per m² of paving |
| `Address` | `custom_lawn_shapes` | JSON, hidden | Every shape drawn, `[{type, path: [{lat, lng}]}]` with type `grass` or `paving` |
| `Address` | `custom_lawn_verified` | Check | **Verified by staff**. Once ticked the customer sees the measurement read only and the API refuses their change |
| `Address` | `custom_lawn_map` | HTML | Where the Address form draws the measuring map. Holds no data |
| `Address` | `custom_area_band` | Link Lawn Area Band, read only | The size band of the lawn |
| `Customer` | `custom_referral_code` | Data, unique, read only | The code a customer shares |
| `Subscription` | `custom_service_address` | Link Address | The property a plan is for. Must be one of the customer's addresses |

They ship in `portal/fixtures/custom_field.json` and reach a site on `bench migrate`.

## Related pages

- [API methods](api.md)
- [Add a service visit](../guides/add-a-service-visit.md)
