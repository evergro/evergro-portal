# Data model

Everything the portal stores or reads. Standard doctypes come first. Every new doctype and custom field has a reason. Names are plain English. All are created in the `portal` app (module `Evergro`) and ship in the repo, so a fresh site gets them on `bench migrate`.

## Standard doctypes the portal reads or writes

| Doctype | Used for | Access |
| :--- | :--- | :--- |
| `User` | The person: login, `full_name`, `first_name`, `mobile_no`, `birth_date`, `user_image`, `user_type = Website User`, role `Customer` | Read, write mobile, birthday and `user_image` (a private `File` attached to the User, spec 007 Phase 4). Password change through the standard helper |
| `Customer` | Name, "customer since" (`creation`), `portal_users` rows that link the login to the customer (one login can have several customers), billing day (spec 016) | Read, write the billing day (spec 016) |
| `Contact` | Not used for the profile. A patch copies its birthday, mobile and photo into blank `User` fields (spec 003 Phase 6) | None |
| `Address` (linked to the customer) | A property | Read, write access notes |
| `Subscription`, `Subscription Plan` | The plan on a property | Read. Spec 010 sets `additional_discount_amount` on a referrer's live subscriptions |
| `Sales Invoice`, `Payment Entry` | Billing history and Pay now. A new subscription invoice's due date is set from the billing day (spec 016) | Read, set `due_date` on a new subscription invoice |
| `Paystack Customer Authorization` | The one card (fields in spec 009) | Read, update through `frappe_paystack` |
| `Email Template` `Portal Invite`, `Report` `Portal Rollout`, `Service Visit`, `Portal User` | The staff rollout (spec 017): the invite wording (fixture), the report of who can use the portal, and the invite that adds a `Portal User` row. The report reads `Paystack Customer Authorization.customer` and `active` only, never the card code | Staff with System Manager; Sales Manager reads the report and the status, but cannot invite (spec 041) |
| `Paystack Payment Log` | Payment page reference | Created by `frappe_paystack` |
| `Lead`, `Lead Source`, `CRM Note` (ERPNext) | Offer, referral, quote, contact form and waitlist requests (specs 010, 025, 027, 062): source the Campaign's name (`Offer page` only on old leads whose campaign is unknown) or `Website contact form`, status `Waitlist` for a pin outside every zone (Property Setter `Lead-status-options`), the story and consent in the Lead `notes` table, the offer in `campaign_name`. ERPNext makes the Customer, links Address and Contact and marks the Lead Converted when a quote to the Lead is accepted. Custom field `custom_crm_lead` (Data, read only) holds the CRM Lead a migrated Lead came from (spec 062). `CRM Lead`, `FCRM Note` are no longer used | Create (guest, rate limited) |
| `Company` | Support phone (`phone_no`) and WhatsApp (`custom_whatsapp`) of the default company | Read |
| `Sales Order` | A once-off promo service, delivered and charged on the day of service | Create (spec 013) |
| `Coupon Code` | Campaign discount tracking | Read |
| `Item`, `Item Price` | Promo prices per bundle and tier | Read |
| `Payment Terms Template`, `Customer Group`, `Territory`, `Selling Settings`, `Accounts Settings`, `Terms and Conditions` | Customer defaults (spec 046): **Due on Receipt** on the Company and Residential, Residential's **Standard Selling** price list, territory **South Africa**, fetch payment terms, **Standard Quotation Terms** (the Company's default selling terms) and **Standard Invoice Terms**. Patches `set_customer_defaults` and `seed_standard_terms` fill only empty values | Create when missing, fill empty values |
| `Holiday List`, `Holiday`, `Company.default_holiday_list` | Public holidays (spec 048): no first visit, Start this plan or reschedule day falls on a date of the default Company's Holiday List. Patch `seed_public_holidays` adds South Africa's public holidays of 2026 and 2027 (Sunday rule included) only where missing; a Company with no list gets **South Africa Public Holidays** as its default, a list that does not cover the years is widened | Create when missing, add missing dates |

## New doctypes

| Doctype | Kind | Why no standard doctype works | Spec |
| :--- | :--- | :--- | :--- |
| `Service Visit` | Normal, shared | `Maintenance Visit` has no skipped or rescheduled status, no before and after photos, no arrival and finish times, no link to the plan price, no budgeted hours and no crew split. The crew app (`evergro_field`) writes it too, so it is created only if it does not exist (global shared-doctype rule) | 006 |
| `Service Visit Task` | Child of Service Visit and of Item (`custom_visit_tasks`), shared | A list of what to do and was done | 006, 056 |
| `Service Visit Crew Member` | Child of Service Visit, shared | One row for each person on the visit, with allocated and actual hours | 006 |
| `Role` **Dispatcher** (a record, not a doctype) | Fixture, desk access | No standard role means "owns the visits". Its reads on `Customer`, `Address`, `Employee`, `Item` are added as Custom DocPerm by `services/dispatcher.py` | 072 |
| `Report` **Visits to close** (a record) | Script Report | A list filter cannot say "up to today" | 072 |
| `Customer Notification Setting` | Normal, one row per customer and channel | Ten switches would need ten custom fields on `Contact` | 011 |
| `Customer Referral` | Normal | Nothing standard records a referred person, status and reward | 010 |
| `Evergro Portal Settings` | Single | Largest profile picture (spec 007), longest access notes (spec 008), discount for each friend, most discount and the standard visit item group (spec 010), billing day change interval (spec 016), largest lawn (spec 019, `max_lawn_area`, 5000), the pricing method and the per m² rates (spec 019 Phase 6). Spec 020 adds `quote_follow_up_agent` (Link User, no default): who gets the ToDo to phone a customer about an Open quote. (`Portal Settings` already exists in Frappe, so this name is different. Frappe's own `max_file_size` is 25 MB, too big for a picture. Support numbers live on `Company`, spec 012. Spec 058 adds `information_officer_name` and `information_officer_email` (Data), named on the Privacy policy page: the page needs a person for POPIA requests and no standard doctype holds one) | 007, 008, 010, 016, 058 |
| `Lawn Area Band` | Normal, with child `Lawn Area Band Plan` | A range of lawn sizes in m² and the Subscription Plan for each frequency. No standard doctype holds a size range. The price stays on the standard Subscription Plan | 019 |
| `Route Zone` | Normal | An area on the map worked on one weekday, with an optional crew (`Employee Group`) and a capacity per day. `Territory` sits on the Customer, and one customer's properties can be in different zones; the owner's diagram names it (route zone) | 021 |
| `Offer Package Option` | Child of Evergro Portal Settings (`package_options`) | Names the Item sold for each package and frequency (`package`, `frequency`, `item`), and `is_hand_priced` for the business packages (`PKG-PROPERTY-...`), which only a quick quote sells. The package Item and its Product Bundle stay the definition. Explicit rows, not a naming rule | 070 |
| `Price Increase` | Submittable, with children `Price Increase Customer` and `Price Increase Rate` | One change of prices from a day: percent, scope, what it does to each customer and rate, and the Item Prices it wrote, so it can be taken back. ERPNext has no tool that raises dated prices, shows the effect first and can be undone; the prices themselves stay Item Prices. The scope field is `only_customer_group`, because Frappe fills a field named `customer_group` from the site's default | 070 |
| `Area Rate Slice` | Child of Evergro Portal Settings (`area_rates`) | The limits of a size slice (its rate is the Item Price of its item in Standard Selling, valid today), or a flat monthly price slice for a size range. `Item Price` has one rate per item and `Pricing Rule` slabs price the whole quantity at the slab rate, so neither gives tax-bracket slices | 025 |
| `Campaign Question` | Child of Campaign (`custom_questions`) | One row for each answer option of a question (also the optional line before it, an image beside it on desktop, the reply after an answer and the reason shown on the plan), with its effect on package, add-on, frequency or measuring. Campaign has no questions. Frappe has no child of a child, so options share the table | 025 |
| `Campaign Deal` | Child of Campaign (`custom_deals`) | Answer-driven deals (free add-on, percent off, coupon). Campaign has only the reward fields of spec 024 | 025 |
| `Web Push Subscription` | Normal, System Manager only; the portal API writes the session user's own | One browser that allows our own Web Push: `user`, `endpoint`, `p256dh`, `auth`, `user_agent`, named by a hash of the endpoint. Frappe v15 keeps no Web Push subscription on the site (its relay keeps Firebase tokens on Frappe's server) and `User` has no list of browsers | 044 |
| ~~`Promo Campaign`~~ | Not built | Replaced by the standard Campaign (spec 025) | 013 |

### Service Visit

Named `SV-YYYY-#####` by the controller's `autoname`, not the doctype's `autoname`, so numbers are never reused after a delete.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `customer` | Link Customer | Required |
| `address` | Link Address | Required. The property |
| `subscription` | Link Subscription | Ties the visit to what the customer buys |
| `service` | Link Item | For example Lawn care. Fetched from the plan when blank: the package, else the one item that is not an add-on |
| `scheduled_date` | Date | Required. Fixed once saved (spec 056): a move is a new visit, the old one marked `Rescheduled` |
| `window_start`, `window_end` | Time | The time window shown to the customer. End after start |
| `status` | Select | `Upcoming`, `Completed`, `Skipped`, `Rescheduled`. Default `Upcoming`. A visit the customer cancels is `Skipped` |
| `reason` | Small Text | Required when `Skipped` or `Rescheduled` |
| `rescheduled_to` | Link Service Visit | Required when `Rescheduled` |
| `customer_request` | Select, read only | Spec 042: blank, `Skipped by customer`, `Reschedule requested`, `Reschedule accepted`, `Reschedule declined`. In the list view; the Desk list shows an open request orange. Kept apart from `status`, because everything that plans the crew reads `Upcoming` |
| `requested_date`, `request_note` | Date, Small Text, read only | Spec 042: the weekday the customer asked for and their optional note |
| `decline_reason` | Small Text, read only | Spec 042: staff's reason, shown to the customer |
| `arrival_time`, `finish_time` | Time | Finish must be after arrival |
| `summary`, `notes` | Small Text | Shown to the customer |
| `team_note` | Data | Shown under the team names |
| `before_photo`, `after_photo` | Attach Image | Private files |
| `tasks` | Table Service Visit Task | Filled from the subscription's plan when a visit is made (spec 056): the `custom_visit_tasks` of each plan row's item |
| `visit_revenue` | Currency, read only | Plan `cost` times quantity, divided by the plan's `custom_visits_per_month` |
| `target_rate` | Currency, read only | Revenue per man-hour used: the Item's rate, else the default Company's rate. Copied so history does not change |
| `budgeted_hours` | Float, read only | `visit_revenue / target_rate` |
| `crew` | Table Service Visit Crew Member | |
| `actual_man_hours` | Float, read only | Sum of the crew rows' `actual_hours`. A row with no `actual_hours` counts the time on site (`finish_time` minus `arrival_time`) |
| `hours_variance` | Float, read only | Budgeted minus actual |
| `revenue_per_man_hour` | Currency, read only | Revenue divided by actual hours. Blank while actual is 0 |

Not customer visible: `visit_revenue`, `target_rate`, `budgeted_hours`, the crew hours, `actual_man_hours`, `hours_variance` and `revenue_per_man_hour`. The customer sees the crew's first names as the team.

`Service Visit Crew Member`: `employee` (Link Employee, required, unique within the visit), `employee_name` (fetched), `allocated_hours` (Float, read only, `budgeted_hours` divided by the number of rows), `actual_hours` (Float, filled by the crew app). Teams of employees are a later change; for now each row is one employee.

Nothing deletes a visit (spec 056): the app marks it Skipped or Rescheduled, and `on_trash` refuses a visit that is not Upcoming or has an arrival, finish, photo, crew hours, a customer request or a visit moved to it.

Naming: `SV-.YYYY.-.#####`. Permissions: System Manager full. `Dispatcher` read and write, no create or delete (spec 072). `Customer` role gets read on rows where `customer` is theirs, through the permission hooks in spec 006.

### Customer Notification Setting

`customer` (Link Customer), `channel` (Select `Email`, `WhatsApp`, `Push`), and five Check fields: `reminders` (default on), `completed` (on), `invoices` (on), `promotions` (off), `referrals` (on). Name is `{customer}-{channel}`, so one row exists for each pair.

### Customer Referral

`referrer` (Link Customer), `referred_name` (Data), `referred_customer` (Link Customer, unique, empty until sign-up), `lead` (Link Lead, read only: the Lead a friend made on the `/refer/<code>` page, spec 010 phase 5 and spec 062; the old Data field `crm_lead` stays, hidden), `status` (`Pending`, `Signed up`, read only, set from `referred_customer`), `referred_on` (Date). No reward is stored: the discount is worked out from the friends' state and written to `Subscription.additional_discount_amount` by `portal.services.referrals` (spec 010).

### Evergro Portal Settings (single)

`max_profile_picture_mb` (Int, 5, created by spec 007). `max_access_notes_length` (Int, 500, spec 008): the most characters in a property's access notes. `card_check_amount` (Currency, 1, spec 009): what a card update charges to prove the card. It is a setting, not code, because prices are configuration. Spec 010 adds `referral_percent_per_friend` (10), `referral_percent_cap` (100) and `referral_item_group` (Link Item Group: the group of the standard visit items; spec 032's patch sets **Maintenance Services** when empty and moves the lawn slices, paving and green waste there). The referral link is `<site URL>/refer/<code>`, so there is no setting for it. Spec 016 adds `billing_day_change_interval_days` (Int, 0 means no limit, the default since 2026-11-30): how many days a customer waits between changes of their billing day. Spec 019 Phase 6 adds the section **Area pricing**: `pricing_method` (Select `Per m²`, `Bands`, default `Per m²`), `weekly_rate_per_square_metre`, `weekly_minimum_per_visit`, `fortnightly_rate_per_square_metre`, `fortnightly_minimum_per_visit` and `weed_control_rate_per_square_metre` (Currency, empty until staff fill them). Prices are configuration, and no standard doctype holds a price per m² with a minimum per visit: an `Item Price` is one rate per unit with no minimum and no link to a frequency. Spec 045 adds `clean_up_percent_of_premium` (Percent, 75): the once-off clean-up costs this share of the property's weekly Premium month; an `Item Price` or a `Pricing Rule` cannot hold a share of another package's price for one property. 0 uses the Item Price. The pavement weed control add-on is priced from its own Item Price per Square Meter, not from `weed_control_rate_per_square_metre`. Spec 060 adds `standard_price_position_percent` (Percent, 65, validated between 1 and 99): Standard costs the Essential month plus this share of the gap up to the Premium month for the same property and frequency, so Standard is no longer priced from its own rates. An `Item Price` holds one rate for one item, not a share of two other packages' prices; the field changes new offers and quotes only, and `fill_portal_settings_defaults` sets the default where it was never saved. Spec 060 also adds the Item `BEN-HARD-SURFACE-WEED` (a benefit in the Standard and Premium bundles, no price, no custom field) and Product Bundle children; it renames the GreenCare Items' display names (only where unchanged), takes `SRV-PAVE-WEED-ADDON` and `SVC-EDGE` out of the offer in code (`RETIRED_ADD_ONS`: the Items stay enabled because ERPNext refuses to invoice a disabled Item) and renames unused package Subscription Plans. Spec 046 gives `fortnightly_uplift_percent` the default 30 and `weed_control_rate_per_square_metre` 0.58, production's values; patch `set_customer_defaults` fills them where they are 0.

### Route Zone

`zone_name` (Data, unique, the name), `weekday` (Select Monday to Saturday, required), `is_active` (Check, 1), `crew` (Link Employee Group), `capacity_per_day` (Int, 0 = no limit), `boundary` (JSON, hidden, the polygon `[{lat, lng}]`, checked like a lawn shape), `boundary_map` (HTML, the Desk map), `default_window_start` and `default_window_end` (Time, spec 072: the time every new visit of the zone copies; no standard doctype holds a time window for an area). Permissions: System Manager and Sales Manager write, Sales User and Dispatcher read. Spec 021 also adds `Evergro Portal Settings.service_visit_weeks_ahead` (Int, 4).

### Area Rate Slice, Campaign Question, Campaign Deal (spec 025)

`Area Rate Slice` rows sit in `Evergro Portal Settings.area_rates`: `item` (Link Item), `measure` (Lawn, Paving, Garden beds, Hedge), `from_area`, `to_area` (0 = no limit) and `is_flat_monthly_price`. It has no rate: the rate is the Item Price of the item in `Standard Selling` valid today (spec 025 Decision 27). Settings also gets `fortnightly_uplift_percent` (Percent, 0) and a third `pricing_method`, `Sliced per m²`. `Campaign Question` rows hold `question_key`, `question`, `why`, `lead_in`, `image`, `answer_key`, `answer_label`, `answer_reply`, `reason`, `effect` (Nothing, Suggest package, Add add-on, Set frequency) and `effect_value`. Spec 026 removes `answer_hint` and the effect `Ask to measure` (the drawing decides what is measured). `Campaign Deal` rows hold `deal_type`, `label`, `value`, `item`, `coupon_code`, `package` and `requires_answer`. The items, the three Product Bundles and the item groups `Offer Packages` and `Offer Add-ons` are records, seeded by a patch.

## Planned by specs 026 to 040 (2026-12-02)

Not built yet. Each has its reason and the standard doctypes considered in its spec's **Doctypes** table.

| Doctype | Field or record | Type | Why no standard one works | Spec |
| :--- | :--- | :--- | :--- | :--- |
| `Lead` | Status `Waitlist` (Property Setter `Lead-status-options`) | Property Setter | A status, not a tag: Lead filters and groups by status (was `CRM Lead Status` until spec 062) | 027, 062 |
| `Address` | Linked to a `Lead` through the standard `links` table | Record link | Lead has no address or pin fields | 027, 062 |
| `Report` | **Waitlist by area**, **Properties by zone** | Script Reports | Reports, not fields | 027, 034 |
| `Item`, `Item Price`, `UOM` | `CHG-CALLOUT` at R0.01 a unit (built); UOM `Month` for the monthly add-ons (built) | Records | The minimum call-out top-up as an invoice line priced by the list, in whole cents; a Month unit says an add-on's price is a month's | 028 |
| `Subscription Plan` | One per priced item and frequency, Based On Price List (built, patch `seed_offer_subscription_plans`) | Records | Plans never hold money | 028 |
| `Quotation` | `custom_subscription` | Link Subscription, read only, allow on submit | The follow-up Notifications read only the Quotation, and must stop once a subscription came from it (a condition cannot query, decisions #58). Built | 028 |
| `Evergro Portal Settings` | `first_visit_lead_days` (built) | Int, 2 | Days staff have to verify a drawing before a first visit | 028 |
| `Subscription Plan Detail` | `custom_first_invoice_discount_percent` (built) | Percent | Rewards and deals on the first invoice: the subscription's own discount is owned by the referral sync, and Pricing Rules and coupons skip subscription invoices | 029 |
| `Customer Group` | `Residential` when missing (built by 028's Make customer) | Record | Production's group for homes; dev lacks it | 028, 029 |
| `Item Group` | `Maintenance Services` when missing; the lawn slices, `SVC-PAVE` and `MAT-WASTE` move into it | Records | The standard visit group for referral discounts | 032 |
| `Campaign` | **Refer a friend** | Record | The referral offer | 032 |
| `Workspace`, `Module Onboarding`, `Onboarding Step` | **Evergro**, **Evergro setup** and eleven steps | Records | Standard onboarding | 031 |
| `Email Template` | **Visit day change** | Fixture | The notice of a new visit day | 034 |
| `Evergro Portal Settings` | `zone_change_notice_days` | Int, 7 | How far ahead a day change starts | 034 |
| `Quotation Item` | `custom_is_optional` (built) | Check | ERPNext's alternative items mean "instead of", not "as well as" | 035 |
| `Quotation Item` | `custom_choice_group` (Data), `custom_is_recommended` (Check) (built) | Option id such as `plan:PKG-STANDARD:Weekly`; the recommended flag | Nothing standard groups lines as "pick one" or marks the recommended option; `is_alternative` pairs one main line with alternatives and drops them from the total | 061 |
| `Quotation Item` | `custom_price_parts` (Code JSON, hidden), `custom_price_basis` (Small Text, read only, not printed) | The parts of a package line's price (rate, visit amount, referral base, GreenCare item) and, for staff only, what it was worked out from. Accepting writes the customer's Item Price from them | The rate card and the drawing may change between the quote and the yes | 070 |
| `Evergro Portal Settings` | `quote_deposit_percent`, `quote_approval_limit` (built) | Percent 50, Currency 0 (approval off, spec 050) | No standard setting holds a deposit or an approval limit | 035 |
| `Evergro Portal Settings` | `quote_deposit_threshold` (built) | Currency, 5000 | A once-off quote above it takes the deposit percent; at or under it is paid in full. No standard setting holds it | 061 |
| `Evergro Portal Settings` | `waitlist_demand_threshold`, `waitlist_demand_radius_km`, `pause_maximum_months`, `pause_maximum_per_year`, `pause_reminder_days`, `pause_fee_per_month`, (built, read by later phases) | Int, Float, Percent, Currency, Select | The waitlist and pause rules are settings, not hard-coded numbers; no standard setting holds them | 061 |
| `Evergro Portal Settings` | `support_phone`, `portal_url` (built) | Data, Data (optional: read from the Company and the site address when empty) | The phone and portal address printed in messages | 061 |
| `Evergro Portal Settings` | `staff_signature_title` (built) | Data, "Client Services" | The one title of every staff email signature. `Employee.designation` differs per person and the owner wants one title. The signature itself is the standard `User.email_signature` | 068 |
| `Evergro Portal Settings` | `prepay_discount_percent`, `prepay_discount_minimum` (built) | Percent 5, Currency 5000 | No standard setting holds a discount for paying an order up front | 050 |
| `Evergro Portal Settings` | `prepay_unpaid_days` (built) | Int, 7 (0 never) | No standard setting holds how long an early-payment discount waits for the money | 050 |
| `Sales Order` | `custom_prepay_accepted_on` (built) | Date, read only, no copy | The standard additional discount may also be given by staff, so it cannot say that an order is Pre-pay, and no field holds the day it was accepted (a staff **Amend** keeps it) | 050 |
| `Quotation Lost Reason` | Too expensive, Found someone else, Not needed now, Wrong scope, Something else (built, patch `add_quote_decline_and_prepay`) | Records | ERPNext's own reasons for a Lost quote | 050 |
| `Workflow`, `Role`, `Workflow State`, `Workflow Action Master` | **Quotation approval**, **Founder**, states Draft, Pending approval, Cancelled, actions Submit, Request approval, Cancel (built) | Records made by the patch `make_quotation_approval_workflow` (fixtures load in file-name order, so the Workflow would load before its Role) | Founder approval above the limit; switched off by the patch `switch_off_quote_approval` (spec 050) | 035 |
| `Workflow`, `Workflow State`, `Workflow Action Master` | **Blog Post Review**, states Draft, In Review, Published, actions Send for review, Approve and publish, Send back, Unpublish (built) | Fixtures. Blogger writes, Website Manager approves; a `validate` hook on Blog Post stops anyone else setting `published` | New blog posts, including the AI employee's, are reviewed before they go live. Two Property Setters turn comments and likes off by default | 058 |
| `Customer Notification Setting` | `channel` option `Push` (built; off until allowed) | Select option | A channel is a row already | 036 |
| `Company` | `custom_google_place_id` (built) | Data | The review link is not an API place ID | 039 |
| `Evergro Portal Settings` | `annual_discount_percent` (built) | Percent, 10 | The discount for paying a year upfront at sign-up; no standard setting holds it and subscription invoices skip Pricing Rules | 043 |
| `Subscription Plan` | A yearly twin ("…, paid yearly", billing interval Year) of each monthly offer plan (built, patch `seed_yearly_subscription_plans`) | Records | A plan's interval is what makes ERPNext bill a year; plans never hold money | 043 |
| `Evergro Portal Settings` | `skip_cut_off_hours`, `reschedule_cut_off_hours`, `reschedule_window_days` (built) | Int 0, 48, 14 | When a customer may skip or ask to move a visit, and how far ahead; no standard setting holds them | 042 |
| `Raven Bot`, `Raven Workspace`, `Raven Channel` | **Evergro Portal**, **Evergro** (only when the site has no workspace), **Skip and reschedule requests** (built, `after_migrate`, only with Raven) | Records | Raven's own records for the staff alert | 042 |
| `Notification Type` | **Visit Tomorrow**, **Visit Done**, **Visit Moved**, **Invoice Issued**, **Payment Received**, **Member Offer**, **Referral Added**, **Referral Active**, **Quote Sent**, **Card Saved**, **Payment Failed**, **Invoice Overdue**, **Service Paused**, **Visit Scheduled**, **Visit Skipped**, **Visit Change Requested**, **Visit Day Changed**, **Plan Started**, **Plan Changed**, **Billing Day Changed**, **Card Expiring**, **Referral Reward**, **Pre-pay Lapsed**, **Sign-up Reminder** (spec 064) (built, fixture; all in `notification_skip_email_types`) | Records | The kind of each customer `Notification Log`: the bell's icon and filter, with no custom field on the log; Frappe never emails them | 044, 049, 050 |
| `Evergro Portal Settings` | `vapid_public_key` (Small Text, read only), `vapid_private_key` (Password, read only), section **Push notifications** (built, made by the patch `make_vapid_keys`) | Keys | Our own Web Push; `Push Notification Settings` holds only the relay's keys | 044 |

## Visit hold (spec 069)

`Evergro Portal Settings.hold_visits_when_overdue` (Check, off): holds the visits of customers tagged `Service Paused`; no standard setting holds it. The state is derived from the standard `Tag Link`; a visit whose day passed on hold gets a standard `Comment` (subject **Visit on hold**). Script report **Visits on hold** lists who is or would be held.

## Notifications (fixtures)

| Notification | Why | Spec |
| :--- | :--- | :--- |
| `Quote Follow-up Day 1`, `Day 3`, `Day 7` | Days 1, 3 and 7 since spec 035 (the patch `remove_quote_follow_up_day_14` deletes the old Day 14); each email carries the quote link through the Jinja method `get_quote_link`. Standard ERPNext Notifications on `Quotation`, event Days After `transaction_date`, only while the status is Open and no subscription was made from the quote (`not doc.custom_subscription`, spec 028). They email the customer the quote PDF. Shipped from the portal, the only app installed for customer-facing ERPNext behaviour | 020 |
| `Pre-pay Discount Lapsed` | The email after an unpaid Pre-pay order lost its discount, with the quote link. Standard ERPNext Notification on `Sales Order`, event Method `portal_prepay_lapsed`, which only the portal calls; shipped enabled | 050 |
| `New Login`, `Password Changed` | Emails to a customer whose login came from a new device, or whose password changed. Notifications on `User`, event Method `portal_new_login` and `portal_password_changed`, called by `login_security` (the `on_login` hook and the wrapped `update_password`). Shipped off | 061 |
| `Sign-up Reminder` | Email of the one reminder to an unpaid offer sign-up. Notification on `Notification Log`. Shipped off | 064 |
| `Visit Done` | Email of the Visit Done kind, ending with the Google review button (`get_review_ask`). Notification on `Notification Log`. Shipped off | 061 |

New storage, none of it a doctype or field: the devices a login used are Info Comments on the `User` (`Known device: <hash of device and browser family>`; the Activity Log keeps the IP but not the user agent, so it cannot hold the device); each review ask is an Info Comment on the `Customer` (`Review ask: <doctype> <name>`). The setting `review_ask_days` (Int, 90) is in **Evergro Portal Settings** > **Messages**. System Settings `login_with_email_link` is switched on with expiry 15 minutes by the patch `enable_email_login_link`.

## Property setters (fixtures)

| Doctype | Field | Property | Value | Why | Spec |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Sales Invoice` | `allocate_advances_automatically` | default | 1 | Every new invoice takes the customer's unallocated advances, so the card check comes off the next invoice. Chosen by the owner on 2026-11-29 (option a) | 009 |
| `Address` | `address_type` | options | the standard list plus `Service` | A garden we look after. No standard type says it (**Other** says nothing, **Shipping** means goods); Billing stays where invoices go. The offer, sign-up and **Make customer** use it with **Preferred Billing Address** ticked, so a new customer has one address (owner, 2026-12-03) | 041 |

## Custom fields (fixtures)

| Doctype | Field | Type | Why | Spec |
| :--- | :--- | :--- | :--- | :--- |
| `Company` | `custom_whatsapp` | Data | Company has a phone field but no WhatsApp field | 012 |
| `Paystack Customer Authorization` | `custom_default` | Check | Exists | 009 |
| `Customer` | `custom_referral_code` | Data, unique, read only | The code a customer shares | 010 |
| `Customer` | `custom_sign_up_unpaid` | Check, read only | Set by an offer sign-up, cleared by the first saved card or payment; while set the portal shows only Finish your sign-up (new, Phase 1) | 064 |
| `Notification Log` | `custom_email_to` | Data (Email), read only | The address a Notification on the log emails, set only when the customer takes that kind by email. A Notification condition cannot read the customer's switches, so the recipient field carries the answer. Nothing standard holds it | 061 |
| `Address` | `image` | Attach Image | The property photo on the card. Existed on the site (added by hand before the `custom_` rule) and served by `get_private_image`, so it is adopted into the fixtures, not renamed | 008 |
| `Address` | `custom_access_notes` | Small Text | Gate and access notes the crew sees | 008 |
| `Address` | `custom_latitude`, `custom_longitude` | Float | The map pin. Address has no coordinates in standard ERPNext. The crew app reads them | 019 |
| `Address` | `custom_lawn_area` | Float | All the grass drawn, in m², the input of the size band. Worked out from `custom_lawn_shapes` on save when shapes exist (one owner: the shapes), typed by staff otherwise | 019 |
| `Address` | `custom_paving_area` | Float, read only | All the paving drawn, in m². Weed control is priced per m² of paving; no standard field holds a paved area. Worked out from the shapes on save | 019 |
| `Address` | `custom_lawn_shapes` | JSON, hidden | Every shape drawn, `[{type: "grass" or "paving", path: [{lat, lng}]}]`, so both areas can be worked out again and staff can check the shapes. No standard field holds a shape. Replaces `custom_lawn_outline` (one lawn, no type), which the patch `move_lawn_outline_to_shapes` turned into one grass shape and removed (owner review 2, 2026-12-01) | 019 |
| `Address` | `custom_area_band` | Link Lawn Area Band, read only | The band the area falls in, so the price lookup and reports do not recompute it | 019 |
| `Address` | `custom_lawn_verified` | Check | **Verified by staff**: staff checked the pin and the shapes. It locks the measurement for the customer: the portal shows it read only and `set_property_location` refuses a change. Staff still edit in Desk and a Desk save keeps it (owner review 2, 2026-12-01; it used to be cleared by a customer save). No standard field records this check | 019 |
| `Address` | `custom_lawn_map` | HTML | Where the Desk form draws the measuring map (the portal's drawing engine). Holds no data | 019 |
| `Address` | `custom_beds_area` | Float, read only | All the garden beds drawn, in m². Standard and Premium are priced per m² of beds. Worked out from the shapes on save; locked by **Verified by staff** | 025 |
| `Campaign` | `custom_audience` | Select | **Audience**: New clients (public offer flow) or Existing clients (a popup on Home). Campaign has no audience field | 025 |
| `Campaign` | `custom_questions_section`, `custom_questions`, `custom_deals` | Section, Table, Table | **Questions and deals** on the Campaign form | 025 |
| `Item` | `custom_visit_tasks` | Table (Service Visit Task) | **Visit tasks**: what the crew does for this item on a visit, one task a row. A new Service Visit copies the tasks of the items on its plan (spec 056). `Item.description` is printed on quotes and invoices, and a Product Bundle only lists children, so neither holds a checklist. Reuses the child doctype `Service Visit Task`; seeded by patch `seed_visit_tasks` | 056 |
| `Subscription` | `custom_service_address` | Link Address | Ties a plan to one property | 008 |
| `Subscription` | `custom_create_service_visits` | Check, default 0 | **Create service visits**: the daily job makes this plan's Service Visits on the zone's weekday. No standard field turns visit making on | 021 |
| `Address` | `custom_route_zone` | Link Route Zone | The zone the property is in. Set by hand, or filled from the pin on save when empty. Address has no zone or territory field | 021 |
| `Campaign` | `custom_offer_section`, `custom_offer_column` | Section and Column Break | **Offer page** on the Campaign form | 024 |
| `Campaign` | `custom_slug` | Data, unique | **Page address**: the `<slug>` of `/offer/<slug>`. Campaign has no field for this, and its name usually comes from a series | 024 |
| `Campaign` | `custom_start_date`, `custom_end_date` | Date | When the offer runs. Campaign has only email schedules, no dates | 024 |
| `Campaign` | `custom_headline`, `custom_offer_text`, `custom_hero_image`, `custom_call_to_action` | Data, Small Text, Attach Image, Data | The landing page content. Campaign has only a description, which stays for staff | 024 |
| `Campaign` | `custom_reward_section`, `custom_reward_column` | Section and Column Break | **Reward** on the Campaign form | 024 |
| `Campaign` | `custom_reward_type`, `custom_reward_value` | Select, Float | The offer's reward (Discount %, Fixed price, Free first cut, Referral discount) and its value. Campaign has no fields for these | 024 |
| `Campaign` | `custom_referral_percent`, `custom_referral_cap` | Percent | The referral discount per active friend and its cap for this campaign. Campaign has no fields for these; Evergro Portal Settings keeps the defaults | 024 |
| `Subscription Plan` | `custom_visits_per_month` | Int, required, at least 1 | Gives the frequency customers see and the budgeted hours | 006, 008 |
| `Item` | `custom_target_hourly_rate` | Currency | Target revenue for each man-hour for that service | 006 |
| `Item` | `custom_before_after_section`, `custom_before_after_column` | Section and Column Break | **Before and after photos** on the Item form (collapsed) | 055 |
| `Item` | `custom_before_image`, `custom_after_image` | Attach Image | A before and after photo of the service, shown on the quotation page only. `image` is the one item picture and has no pair | 055 |
| `Item` | `custom_before_after_caption` | Data | One line under the pair. Read with the photos by `portal.services.before_after.get_before_after` | 055 |
| `Company` | `custom_google_review_url` | Data (URL) | Where **Rate us** sends a customer after a completed visit. No standard field holds a review link | 006 |
| `Company` | `custom_default_target_hourly_rate` | Currency | Company-wide target revenue for each man-hour, used when the service has none | 006 |
| `Customer` | `custom_billing_day` | Select, 1 to 28, 31 or blank. 31 means the last day of the month (owner, 2026-11-30; the customer picking the 29th, 30th or 31st gets it) | The one day of the month all the customer's subscription invoices fall due. ERPNext has no per-customer billing day: Payment Terms count days after the invoice, not a day of the month | 016 |
| `Customer` | `custom_billing_day_changed_on` | Date, read only | When the customer last changed the billing day in the portal, for the change limit. Set by `update_billing_day` only, so an agent's Desk change does not count | 016 |
| `Item Price` | `custom_property` | Link Address | The property a customer's price is for. A customer may have two properties on one package, and ERPNext allows one price of an item a day for each customer; the override `EvergroItemPrice` adds the property to that check. The standard `reference` is overwritten with the customer's name | 070 |
| `Item Price` | `custom_price_source` | Select Rate card, Custom | Whether the price was worked out from the rate card or set by hand, so a later repricing knows which it may change | 070 |
| `Item Price` | `custom_visit_amount`, `custom_referral_base` | Currency | The parts of the one price that visit hours and visit discounts (without GreenCare) and the referral discount (standard visit work only) are worked from. One line no longer shows them | 070 |
| `Item Price` | `custom_extra_item` | Link Item | The GreenCare size inside the price, so visits still list its tasks | 070 |
| `Item Price` | `custom_reason` (Small Text), `custom_review_date` (Date) | Why a price was set by hand, and when to look at it again (12 months) | 070 |
| `Subscription` | `custom_discount_percent` (Percent), `custom_discount_amount` (Currency), section and column break | The discount staff agree on a plan, off every invoice. The standard amount field belongs to the referral sync, which writes over it, and ERPNext's standard percent, when set, replaces every amount on the invoice | 070 |
| `Subscription` | `custom_is_biweekly_in_winter` (Check) | The plan is every two weeks between **Evergro Portal Settings** `winter_starts_on` and `winter_ends_on` (Date, only day and month count) and weekly the rest of the year. ERPNext has no plan that changes with the season | 076 |
| `Subscription` | `custom_move_to_package` (Link Item) | The package the owner chose for a plan from before the packages, read once by `services/package_migration.py` and emptied by it. No standard field can say what a plan is to become, and guessing it from the old item could change what the customer gets | 070 |
| `Item` | `RULE-MIN-VISIT-WEEKLY`, `RULE-MIN-VISIT-BIWEEKLY` (records, patch `seed_minimum_visit_prices`) | The least a visit costs, as a dated Item Price per Visit. The two settings fields hold one undated figure and are the fallback on a site without these prices. Evergro Portal Settings adds `price_increase_notice_days` (Int, 30) and `price_review_months` (Int, 12) | 070 |

### Desk layout (owner review 2, 2026-12-01)

Layout only: no fieldname or type of a data field changed. Each standard doctype's portal fields sit in one labelled section, made of Section and Column Break custom fields that hold no data:

| Doctype | Section | What is in it |
| :--- | :--- | :--- |
| `Address` | **Lawn and property** (`custom_property_section`, after the address), then **Lawn map** (`custom_lawn_map_section`, full width) and **Map pin** (`custom_pin_section`, collapsed) | Photo and access notes; lawn area, paving area, band and **Verified by staff**; the measuring map; latitude and longitude |
| `Customer` | **Portal** (`custom_portal_section`) at the top of the **Portal Users** tab, then **Portal users** (`custom_portal_users_section`) over the standard table | Billing day and when the customer changed it; the referral code |
| `Company` | **Customer portal** (`custom_portal_section`, after the company details) | WhatsApp number and Google review link; default target rate per man-hour |

`Subscription.custom_service_address`, `Subscription Plan.custom_visits_per_month`, `Item.custom_target_hourly_rate` and `Paystack Customer Authorization.custom_default` stay next to the standard field they belong with: a section for one field adds clutter, not order. The app's own doctypes got the same treatment: Service Visit has three tabs (Details, Photos, Crew and budget) and shows **Reason** and **Rescheduled to** only for the statuses that need them; Customer Referral, Customer Notification Setting, Lawn Area Band and Evergro Portal Settings have labelled sections in two columns, a title field where it helps (the friend's name, the band) and list sorting and filters.

## Roles and permissions

- `Customer` is a standard role. Customers are `Website User` accounts, so Desk (`/app`) refuses them.
- The portal never opens standard `/api/resource` access to customers. Customers read data only through `portal.api.portal`, which checks ownership (spec 003). The `Service Visit` permission hooks add defence in depth and let private photos load. 

## Unpaid sign-up follow-up (spec 064 Phase 3)

Evergro Portal Settings, section **Unpaid sign-ups**: `chase_unpaid_sign_ups` (Check, off), `sign_up_reminder_days` (Int, 1, 0 never), `sign_up_cancel_days` (Int, 3, 0 never). The patch `set_sign_up_follow_up_days` fills the days. No new field or doctype: a cancelled sign-up is a `Customer` still flagged `custom_sign_up_unpaid`, `disabled`, with an Info `Comment` (subject **Sign-up cancelled**). Staff follow-up is a standard `ToDo` on the Customer.

## Home payment alert and ready for visits (spec 073)

No storage. `HomeData.paymentAlert` is derived from `Sales Invoice`, `Paystack Payment Log`, `Dunning` and `Payment Entry`. What a plan lacks before visits is derived in `zone_properties.get_missing` and shown on the Subscription form and in **Properties by zone**.

## Static content kept in the frontend (v1)

Marketing copy that changes rarely stays in `frontend/src/config/promo/*.json`, reviewed in pull requests: guide questions, intro slides, FAQs, how-it-works steps, analysis steps, house layouts, map config, member promos. Move one into a doctype only when someone other than a developer needs to edit it. The Google Maps key is never in these files: it comes from the site config `google_maps_api_key` through `get_map_config` (spec 013).
- Question pictures (spec 048): `portal/public/images/questions/{lawn,beds,dog,pool,overgrown}.webp`, the default picture of a Campaign Question by key (`offer_flow.QUESTION_PHOTOS`). The Campaign Question's own **Image** wins.

## Spec 061 Phase 6: pause and plan change

`Subscription` custom fields (read only, no copy): `custom_paused_from`, `custom_paused_until`, `custom_pause_confirmed_on`, `custom_pause_reminded_on` (Date) and `custom_pending_change` (Long Text, the new plan rows as JSON), `custom_pending_change_from` (Date). No standard Subscription field holds a customer pause or a change that waits for the next period. Cancel uses the standard `cancel_at_period_end`. Evergro Portal Settings: `cancellation_reasons` (Small Text, one reason a line). Item `SVC-PAUSE-FEE` (made by patch `make_plan_items`). Notification Log custom fields `custom_whatsapp_to`, `custom_whatsapp_first_name`, `custom_whatsapp_text`, `custom_whatsapp_link`: what the WhatsApp Notification of a message reads, because it takes its values only from fields of the trigger document. Spec 068 adds `custom_whatsapp_button_path`, `custom_whatsapp_attachment` (Small Text), `custom_whatsapp_template` (which of two templates of one type) and `custom_whatsapp_value_3`, `_4`, `_5` (Data), and the Notification Types `Quote Follow-up Day 1`, `3` and `7`. An answered quote uses the standard `Quotation.status` value `Replied`. `WhatsApp Message.label` holds `Evergro quote sent|answer|question: <Quotation>` on our messages. `Quotation` has a class override that keeps `Replied`. The "change my quote" form is a `WhatsApp Flow` record named `quote_change_request`.
